"""Full app startup + endpoint smoke test."""
import sys, json
sys.path.insert(0, '.')

from app import create_app

app = create_app()

with app.test_client() as client:
    # /health
    r = client.get('/health')
    d = r.get_json()
    print("/health  ->", r.status_code)
    print("  status         :", d["status"])
    print("  active_model   :", d["active_model"])
    print("  active_embedding:", d["active_embedding"])
    print("  document_count :", d["document_count"])

    # /models
    r = client.get('/models')
    d = r.get_json()
    print("/models  ->", r.status_code, "| models:", len(d["models"]))

    # /sources
    r = client.get('/sources')
    d = r.get_json()
    print("/sources ->", r.status_code, "| sources:", d["sources"])

    # /chat  (real OpenAI call)
    if app.vector_store.count() > 0:
        payload = json.dumps({"question": "What are the top attractions in Cairo?"})
        r = client.post('/chat', data=payload, content_type='application/json')
        d = r.get_json()
        print("/chat    ->", r.status_code)
        print("  answer :", d.get("answer", d.get("error", ""))[:120])
        print("  sources:", len(d.get("sources", [])))
        print("  model  :", d.get("model"))
    else:
        print("/chat    -> SKIPPED (no documents yet)")

print()
print("Startup test PASSED")
