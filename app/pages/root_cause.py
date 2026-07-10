import os
from dotenv import load_dotenv
import json
import numpy as np
import requests
import streamlit as st

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_URL = os.getenv("GROQ_URL")
GROQ_MODEL = os.getenv("GROQ_MODEL")


# RETRIEVAL -> extrag contextul din pkl
def extract_context(transformer_results, pod):
    if pod not in transformer_results:
        return None

    scores = np.array(transformer_results[pod]['scores'])
    threshold = float(transformer_results[pod]['threshold'])
    labels = transformer_results[pod]['labels']
    n_anom = int(np.sum(scores > threshold))
    total = len(scores)

    # distributia faults detectate
    faults = [str(l) for s, l in zip(scores, labels)
              if s > threshold and str(l) != 'normal']
    fault_counts = {}
    for f in faults:
        fault_counts[f] = fault_counts.get(f, 0) + 1
    top_fault = max(fault_counts, key=fault_counts.get) if fault_counts else 'none'

    anom_scores = scores[scores > threshold]
    avg_score = float(np.mean(anom_scores)) if len(anom_scores) > 0 else 0.0
    max_score = float(np.max(anom_scores)) if len(anom_scores) > 0 else 0.0

    context = f"""ANOMALY DETECTION DATA FOR POD: {pod}

DETECTION SUMMARY:
- Anomalous time windows detected: {n_anom} out of {total} analyzed ({n_anom/total*100:.1f}%)
- Alerting threshold (anomaly score): {threshold:.6f}
- Average anomaly score during incidents: {avg_score:.6f}
- Peak anomaly score: {max_score:.6f} ({(max_score/threshold):.1f}x above threshold)

FAULT TYPE DISTRIBUTION (detected incidents by type):
{json.dumps(fault_counts, indent=2) if fault_counts else "No faults detected - pod operating normally"}

DOMINANT FAULT TYPE: {top_fault}

FAULT TYPE REFERENCE (for diagnosis):
- cpu-hog: process consuming excessive CPU; typical signature is a sudden spike
  followed by a sustained plateau near the limit. Common cause: infinite loop or
  unbounded computation exceeding cgroup CPU limits.
- memory-leak: monotonic RAM growth without release; heap is not garbage-collected.
  Risk: OOMKill when the memory limit is reached.
- network-delay: increased latency and RX/TX divergence. Common cause: CNI issue
  or network policy misconfiguration.
- packet-loss: discontinuities in net_rx/net_tx traffic. Common cause: congestion
  or QoS misconfiguration.
- pod-crash: container lifecycle interruption, restart counter spike. Common cause:
  OOMKilled or failing liveness probe.
"""
    return context


# GENERATION -> apel catre LLM (Groq) cu context + intrebare
def generate_llm_response(query, context, pod):

    system_prompt = (
        "You are an on-call assistant for cloud operators managing a Kubernetes "
        "cluster. You help with incident triage and root cause analysis based on "
        "anomaly detection results.\n"
        "Rules:\n"
        "- Answer ONLY using the telemetry data provided in the context. "
        "If the answer is not in the data, say so.\n"
        "- Always include concrete numbers from the context.\n"
        "- When recommending actions, give specific kubectl commands.\n"
        "- Be concise and operational: what happened, likely cause, what to do next.\n"
        "- Do NOT discuss the internal architecture or training of the detection "
        "model. Focus on the incident and remediation.\n"
        "- Answer in plain text with short lines and simple dashes for lists. "
        "Do not use markdown headers or bold.\n"
        f"- The operator is currently investigating pod: {pod}."
    )

    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user",
             "content": f"CONTEXT DATA:\n{context}\n\nOPERATOR QUESTION: {query}"}
        ],
        "temperature": 0.2,
        "max_tokens": 500
    }
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    try:
        r = requests.post(GROQ_URL, headers=headers, json=payload, timeout=30)
        if r.status_code == 200:
            return r.json()["choices"][0]["message"]["content"], True
        else:
            return f"Groq API error {r.status_code}: {r.text[:200]}", False
    except Exception as e:
        return f"Groq API request failed: {str(e)}", False


# FALLBACK -> rule-based
def generate_rule_based_response(transformer_results, query, pod):
    query_lower = query.lower()
    if pod not in transformer_results:
        return f"No telemetry data available for `{pod}`."

    scores = np.array(transformer_results[pod]['scores'])
    threshold = float(transformer_results[pod]['threshold'])
    labels = transformer_results[pod]['labels']
    n_anom = int(np.sum(scores > threshold))
    total = len(scores)
    faults = [str(l) for s, l in zip(scores, labels)
              if s > threshold and str(l) != 'normal']
    top_fault = max(set(faults), key=faults.count) if faults else 'none'

    fault_counts = {}
    for f in faults:
        fault_counts[f] = fault_counts.get(f, 0) + 1

    # root cause
    if any(w in query_lower for w in ['cauza', 'de ce', 'why', 'root', 'anomalie', 'motiv', 'explain',
                                      'happened', 'incident']):
        if top_fault == 'none':
            return (f"Status: normal\n\n`{pod}` is operating within normal "
                    f"bounds - no incidents detected.")
        report = (f"Incident report: `{pod}`\n\n"
                  f"Primary fault: `{top_fault.upper()}`\n\n"
                  f"Fault distribution: {fault_counts}\n\n"
                  f"Anomalous windows: {n_anom} / {total} "
                  f"({n_anom/total*100:.1f}%)\n\n")
        if 'cpu' in top_fault:
            report += ("Pattern: sustained CPU saturation.\n\n"
                       "Likely cause: process in a loop exceeding CPU limits.\n\n"
                       f"Next step: `kubectl describe pod {pod}` + check CPU limits.")
        elif 'memory' in top_fault:
            report += ("Pattern: monotonic RAM increase (memory leak).\n\n"
                       "Likely cause: heap not released by the application.\n\n"
                       "Next step: heap profiling + controlled pod restart.")
        elif 'network' in top_fault:
            report += ("Pattern: RX/TX divergence and increased latency.\n\n"
                       "Likely cause: network policy misconfiguration or CNI issue.\n\n"
                       "Next step: check CNI + network policies.")
        elif 'packet' in top_fault:
            report += ("Pattern: discontinuities in net_rx / net_tx.\n\n"
                       "Likely cause: packet loss or congestion.\n\n"
                       "Next step: check QoS + network policies.")
        else:
            report += ("Pattern: container restarts detected.\n\n"
                       "Likely cause: OOMKilled or failing liveness probe.\n\n"
                       f"Next step: `kubectl logs {pod} --previous`")
        return report

    # Mitigation runbook
    elif any(w in query_lower for w in ['recomand', 'fix', 'rezolv', 'mitigation',
                                        'actiune', 'runbook', 'steps', 'do']):
        return (f"Mitigation runbook: `{pod}`\n\n"
                f"1. Check pod status: `kubectl get pod -l app={pod}`\n\n"
                f"2. Collect logs: `kubectl logs {pod} --tail=500 --timestamps`\n\n"
                f"3. Check resource usage: `kubectl top pod -l app={pod}`\n\n"
                f"4. Alerting threshold in use: `{threshold:.4f}` - set a Grafana "
                f"alert when `anomaly_score > {threshold:.4f}`")

    # status pod
    elif any(w in query_lower for w in ['status', 'stare', 'health', 'ok']):
        rate = n_anom / total * 100 if total > 0 else 0
        level = "CRITICAL" if rate > 20 else ("WARNING" if n_anom > 50 else "OK")
        return (f"Pod status: `{pod}`\n\n"
                f"Level: {level}\n\n"
                f"Anomalous windows: {n_anom} / {total} ({rate:.1f}%)\n\n"
                f"Dominant fault: `{top_fault}`")

    else:
        return (f"Context loaded for `{pod}` - {n_anom} anomalous windows detected, "
                f"dominant fault: `{top_fault}`.\n\n"
                "You can ask about:\n"
                "- root cause: what caused the incidents on this pod\n"
                "- mitigation steps: concrete remediation actions\n"
                "- status: current health level of the pod")


# ROUTER -> RAG daca exista API key, daca nu rule-based
def generate_response(transformer_results, query, pod):
    if GROQ_API_KEY:
        context = extract_context(transformer_results, pod)
        if context is None:
            return f"No telemetry data available for `{pod}`."
        response, ok = generate_llm_response(query, context, pod)
        if ok:
            return response
        # apel esuat -> fallback rule-based (eroarea nu ajunge la operator)
    return generate_rule_based_response(transformer_results, query, pod)


def render(transformer_results, selected_pod):
    st.markdown(
        f"Root Cause Analysis - <span style='color:#2d88c3'>{selected_pod}</span>",
        unsafe_allow_html=True)

    mode = f"RAG + LLM ({GROQ_MODEL})" if GROQ_API_KEY else "Rule-based"
    mode_color = "#3aaa72" if GROQ_API_KEY else "#e8a838"
    st.markdown(
        f"<div style='font-size:0.72rem; color:{mode_color}; font-family:monospace; "
        f"margin-bottom:1rem;'>mode: {mode}</div>",
        unsafe_allow_html=True)

    if st.session_state.get('last_pod') != selected_pod:
        st.session_state.messages = [{
            "role": "assistant",
            "content": (f"Context loaded for `{selected_pod}`. "
                        f"Ask about root cause, mitigation steps, or pod status.")
        }]
        st.session_state['last_pod'] = selected_pod

    if "messages" not in st.session_state:
        st.session_state.messages = [{
            "role": "assistant",
            "content": (f"Context loaded for `{selected_pod}`. "
                        f"Ask about root cause, mitigation steps, or pod status.")
        }]

    for message in st.session_state.messages:
        role_label = "chatbot" if message["role"] == "assistant" else "user"
        role_color = "#2d88c3" if message["role"] == "assistant" else "#4d6275"
        bg_color = "#0d1c2e" if message["role"] == "assistant" else "#111d2e"
        content_html = message['content'].replace('\n', '<br>')
        st.markdown(
            f"<div style='background:{bg_color}; border:1px solid #162033; "
            f"border-radius:6px; padding:0.8rem 1rem; margin-bottom:0.6rem;'>"
            f"<div style='font-size:0.68rem; text-transform:uppercase; letter-spacing:0.08em; "
            f"color:{role_color}; margin-bottom:0.4rem;'>{role_label}</div>"
            f"<div style='color:#b8c9dc; font-size:0.88rem; line-height:1.6;'>{content_html}</div>"
            f"</div>",
            unsafe_allow_html=True)

    if prompt := st.chat_input(f"Ask about {selected_pod}..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.spinner("Analyzing..."):
            response = generate_response(transformer_results, prompt, selected_pod)
        st.session_state.messages.append({"role": "assistant", "content": response})
        st.rerun()