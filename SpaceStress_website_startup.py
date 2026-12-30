# Run after your existing master startup cell.
from pathlib import Path
from google.colab import files, output
import shutil, subprocess, sys, time, requests
project = Path('/content/SpaceStress_AI')
backup = Path('/content/drive/MyDrive/SpaceStress_AI_Backup')
assert (project / 'app.py').exists(), 'Run the master startup cell first.'
backup.mkdir(parents=True, exist_ok=True)
html = backup / 'SpaceStress_AI_v2.html'
if not html.exists():
    uploaded = files.upload()
    html.write_bytes(uploaded['SpaceStress_AI_v2.html'])
shutil.copy2(html, project / html.name)
wrapper = 'from pathlib import Path\nfrom fastapi.responses import FileResponse\nfrom app import app\nfrom predict import score\n\nROOT = Path(__file__).resolve().parent\n\n@app.get("/website")\ndef website():\n    return FileResponse(ROOT / "SpaceStress_AI_v2.html", media_type="text/html")\n\n@app.get("/api/health")\ndef health():\n    return {"status": "ready" if (ROOT / "results/pilot_model.joblib").is_file() else "missing model"}\n\n@app.post("/api/demo")\ndef demo():\n    dataset = next((ROOT / "data").glob("GLDS-37*.csv"))\n    results = score(dataset, "OSD-37-compatible")\n    return {"status": "success", "total_samples": len(results), "predictions": results.to_dict(orient="records")}\n'
(project / 'website_app.py').write_text(wrapper)
(backup / 'website_app.py').write_text(wrapper)
website_server = globals().get('website_server')

if website_server is not None and website_server.poll() is None:
    website_server.terminate()
    website_server.wait(timeout=10)
website_server = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'website_app:app', '--host', '127.0.0.1', '--port', '8001'], cwd=str(project))
for _ in range(40):
    try:
        r = requests.get('http://127.0.0.1:8001/api/health', timeout=2)
        if r.ok and r.json().get('status') == 'ready':
            break
    except requests.RequestException:
        pass
    time.sleep(1)
else:
    raise RuntimeError('Website server did not become ready')
r = requests.post('http://127.0.0.1:8001/api/demo', timeout=120)
r.raise_for_status()
print('Demo samples:', r.json()['total_samples'])
output.serve_kernel_port_as_iframe(8001, path='/website', height=850)
