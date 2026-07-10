import pickle

with open('data/forecast_results.pkl', 'rb') as f:
    forecast_results = pickle.load(f)

# ce chei are dictionarul
print("Keys top-level:", list(forecast_results.keys())[:5])

first_pod = list(forecast_results.keys())[0]
print(f"\nPod: {first_pod}")
print(f"Keys per pod: {list(forecast_results[first_pod].keys())}")

# verif dimensiunile fiecarei chei
for key, val in forecast_results[first_pod].items():
    try:
        print(f"{key}: shape={val.shape if hasattr(val, 'shape') else len(val)}, type={type(val).__name__}")
    except:
        print(f"{key}: {type(val).__name__}")