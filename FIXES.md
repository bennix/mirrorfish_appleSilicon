# MiroFish Apple Silicon — Complete Bug Fixes & Patches Log

**Platform:** Mac Studio (Apple Silicon, aarch64)
**Fork used:** bennix/mirrorfish_appleSilicon
**Original:** 666ghj/MiroFish
**Sessions:** April 12-14, 2026
**Status:** All bugs resolved. Full pipeline operational.
**Total fixes:** 13 (11 core bugs + 2 frontend fixes)

---

## Working .env Configuration (Scrubbed Template)

```env
LLM_API_KEY=mlx
LLM_BASE_URL=http://localhost:8080/v1
LLM_MODEL_NAME=mlx-community/Qwen3-4B-4bit
ZEP_API_KEY=YOUR_ZEP_CLOUD_API_KEY_HERE
LLM_BOOST_API_KEY=
LLM_BOOST_BASE_URL=
LLM_BOOST_MODEL_NAME=
AGENT_PROVIDER=mlx
REASONING_PROVIDER=mlx
REPORT_PROVIDER=ollama
REPORT_MODEL=qwen3:14b
ANALYSIS_PROVIDER=mlx
MLX_BASE_URL=http://localhost:8080/v1
```

**Critical notes:**
- `LLM_BASE_URL` must be `http://` not `https://` — this is the single most common failure point
- `LLM_BOOST_API_KEY` must be empty string, not placeholder text like `your_api_key_here`
- `LLM_MODEL_NAME` must match exact mlx-lm model ID format
- `ANALYSIS_PROVIDER` must be `mlx` not `ollama`
- `REPORT_MODEL` must be explicitly set; do not leave unset

---

## Bug Fixes: Complete List

---

### Bug 1: Browser File Upload Broken
**Status:** WORKAROUND (not fully fixed at source)
**File:** `frontend/src/views/Home.vue`
**Symptom:** File uploaded via browser UI does not reach the backend. Process page loads empty.
**Cause:** Vue reactive store loses File objects during navigation from Home.vue to Process.vue. The `setPendingUpload()` function uses dynamic `import()` which is asynchronous; the file reference is lost before Process.vue reads it.
**Workaround:** Use curl directly for all file uploads and simulation operations. Do not use the browser UI for uploads. See curl workflow section below.
**Proper fix (future):** Move the API call into Home.vue before navigation fires, eliminating the async store handoff entirely.

---

### Bug 2: EntityEdgeSourceTarget Missing model_dump()
**Status:** FIXED
**File:** `backend/app/utils/local_zep/client.py`
**Symptom:** Crash on graph build. `AttributeError: model_dump`.
**Cause:** Local placeholder class `EntityEdgeSourceTarget` had no `__init__`, `model_dump()`, or `dict()` methods. Zep Cloud SDK called `st.model_dump()` on it and crashed.
**Fix:** Add the following methods to the class:
```python
def __init__(self, **kwargs):
    for key, value in kwargs.items():
        setattr(self, key, value)

def model_dump(self):
    return self.__dict__

def dict(self):
    return self.__dict__
```

---

### Bug 3: Zep Cloud SDK st.dict() Compatibility
**Status:** FIXED
**File:** `backend/.venv/lib/python3.12/site-packages/zep_cloud/external_clients/graph.py`
**Symptom:** Crash during graph edge creation. `AttributeError: dict`.
**Cause:** SDK called `.dict()` on `EntityEdgeSourceTarget` objects but Pydantic v2 uses `.model_dump()`.
**Fix:**
```bash
sed -i '' 's/st.dict()/st.model_dump()/g' \
  backend/.venv/lib/python3.12/site-packages/zep_cloud/external_clients/graph.py
```

---

### Bug 4: ANALYSIS_PROVIDER Routing to Ollama
**Status:** FIXED
**File:** `.env`
**Symptom:** Ontology generation fails or routes incorrectly.
**Cause:** `ANALYSIS_PROVIDER=ollama` sent ontology generation to Ollama which did not recognize the mlx model name.
**Fix:**
```env
# WRONG
ANALYSIS_PROVIDER=ollama

# CORRECT
ANALYSIS_PROVIDER=mlx
```

---

### Bug 5: LLM_MODEL_NAME Wrong Format
**Status:** FIXED
**File:** `.env`
**Symptom:** Model not found error during agent LLM calls.
**Cause:** `LLM_MODEL_NAME=qwen3-4b-4bit` did not match the actual model ID served by mlx-lm.
**Fix:**
```env
# WRONG
LLM_MODEL_NAME=qwen3-4b-4bit

# CORRECT
LLM_MODEL_NAME=mlx-community/Qwen3-4B-4bit
```

---

### Bug 6: REPORT_MODEL Not Set
**Status:** FIXED
**File:** `.env`
**Symptom:** Report generation fails or falls back to wrong model.
**Cause:** `REPORT_MODEL` was unset, causing report generation to fall back to `LLM_MODEL_NAME` which Ollama does not recognize.
**Fix:**
```env
REPORT_MODEL=qwen3:14b
```

---

### Bug 7: LLM_BASE_URL Using HTTPS Instead of HTTP
**Status:** FIXED — THIS IS THE MOST CRITICAL FIX
**File:** `.env`
**Symptom:** Every simulation run produces zero agent actions, zero posts, zero comments across all rounds. Pipeline runs silently but nothing happens.
**Cause:** `LLM_BASE_URL=https://localhost:8080/v1` used HTTPS. mlx-lm runs plain HTTP. Every agent LLM call failed silently with an SSL handshake error.
**Fix:**
```env
# WRONG
LLM_BASE_URL=https://localhost:8080/v1

# CORRECT
LLM_BASE_URL=http://localhost:8080/v1
```
**Note:** Check this first if your agents produce zero actions. This single misconfiguration caused days of debugging.

---

### Bug 8: MLX Routing Missing in Simulation Script
**Status:** FIXED
**File:** `backend/scripts/run_parallel_simulation.py`
**Symptom:** Agents fall through to broken cloud provider path. No local inference.
**Cause:** Script only checked for Ollama or cloud providers. No mlx-lm routing path existed.
**Fix:** Add `is_mlx` detection block using `ModelPlatformType.OPENAI_COMPATIBLE_MODEL` with correct HTTP URL:
```python
is_mlx = (
    os.environ.get('AGENT_PROVIDER', '').lower() == 'mlx'
    or 'localhost:8080' in os.environ.get('LLM_BASE_URL', '')
)
if is_mlx:
    model_platform = ModelPlatformType.OPENAI_COMPATIBLE_MODEL
    model_config = {
        'model': os.environ.get(
            'LLM_MODEL_NAME',
            'mlx-community/Qwen3-4B-4bit'
        ),
        'api_base': 'http://localhost:8080/v1',
        'api_key': 'mlx'
    }
```

---

### Bug 9: Simulation Hour Offset — Agents Never Activate
**Status:** FIXED
**File:** `backend/scripts/run_parallel_simulation.py`
**Symptom:** Short simulations (under 20 rounds) produce zero agent activations even after Bug 7 is fixed.
**Cause:** Simulations started at hour 0. Agents have `active_hours` set from 9-23. Short simulations never reached hour 9, so no agents ever activated.
**Fix:** Add 9-hour offset to `simulated_minutes` calculation:
```python
# Add this offset so simulation starts at hour 9
simulated_minutes = (round_num * 60) + (9 * 60)
```

---

### Bug 10: Subprocess Environment Missing OPENAI_API_BASE_URL
**Status:** FIXED
**File:** `backend/app/services/simulation_runner.py`
**Symptom:** Simulation subprocess cannot reach mlx-lm. Agents fail silently inside subprocess.
**Cause:** Simulation subprocess did not inherit `OPENAI_API_BASE_URL` from the parent process. The env dict only added UTF-8 encoding settings.
**Fix:** Add environment variables explicitly to subprocess env dict:
```python
env['OPENAI_API_BASE_URL'] = 'http://localhost:8080/v1'
env['OPENAI_API_KEY'] = 'mlx'
env['LLM_BASE_URL'] = 'http://localhost:8080/v1'
env['LLM_MODEL_NAME'] = os.environ.get(
    'LLM_MODEL_NAME',
    'mlx-community/Qwen3-4B-4bit'
)
```

---

### Bug 11: LLM_BOOST Placeholder Config Activates Broken Path
**Status:** FIXED
**File:** `.env`
**Symptom:** Second broken model instance appears alongside correct mlx instance. Unpredictable routing.
**Cause:** `LLM_BOOST_API_KEY=your_api_key_here` activated the boost model path with an invalid configuration string rather than being disabled.
**Fix:** Set all boost variables explicitly to empty strings:
```env
LLM_BOOST_API_KEY=
LLM_BOOST_BASE_URL=
LLM_BOOST_MODEL_NAME=
```

---

### Bug 12: Home.vue Async Import Race Condition
**Status:** FIXED
**File:** `frontend/src/views/Home.vue`
**Symptom:** File selected in browser UI disappears before reaching Process.vue.
**Cause:** Dynamic `import()` for store was asynchronous, losing the file reference before navigation completed.
**Fix:** Replace dynamic import with static import at top of file:
```javascript
// WRONG
const { setPendingUpload } = await import('@/stores/upload')

// CORRECT (add to top of file)
import { useUploadStore } from '@/stores/upload'

// Then in the upload handler:
const uploadStore = useUploadStore()
uploadStore.setPendingUpload(file)
```

---

### Bug 13: Vite Proxy Wrong Port
**Status:** FIXED
**File:** `frontend/vite.config.js`
**Symptom:** Frontend API calls fail. Network errors in browser console.
**Cause:** Vite proxy was pointing to port 5002 instead of 5001 where Flask backend actually runs.
**Fix:**
```javascript
// WRONG
target: 'http://localhost:5002'

// CORRECT
target: 'http://localhost:5001'
```

---

## Curl Workflow (Browser Upload Workaround)

Use this curl workflow for all simulations since browser UI upload is unreliable (Bug 1).

```bash
# Step 1: Start MiroFish
cd /path/to/mirrorfish_appleSilicon
bash start_all.sh

# Step 2: Upload seed document and generate ontology
curl -X POST http://localhost:5001/api/graph/ontology/generate \
  -F "simulation_requirement=YOUR PREDICTION QUESTION HERE" \
  -F "files=@/path/to/your/seed_document.txt"
# Returns: project_id and task_id

# Step 3: Check ontology status (repeat until status: completed)
curl http://localhost:5001/api/graph/task/TASK_ID

# Step 4: Build knowledge graph
curl -X POST http://localhost:5001/api/graph/build \
  -H "Content-Type: application/json" \
  -d '{"project_id": "proj_XXXX"}'
# Returns: task_id

# Step 5: Check graph build status (repeat until status: completed)
curl http://localhost:5001/api/graph/task/TASK_ID

# Step 6: Generate agents
curl -X POST http://localhost:5001/api/simulation/agents/generate \
  -H "Content-Type: application/json" \
  -d '{"project_id": "proj_XXXX"}'

# Step 7: Run simulation
curl -X POST http://localhost:5001/api/simulation/run \
  -H "Content-Type: application/json" \
  -d '{"project_id": "proj_XXXX", "rounds": 20}'

# Step 8: Generate report
curl -X POST http://localhost:5001/api/report/generate \
  -H "Content-Type: application/json" \
  -d '{"simulation_id": "sim_XXXX"}'
```

---

## Privacy Notice

This document contains no API keys, tokens, passwords, or credentials.
All sensitive values in the `.env` template above use placeholder text.
Do not add real credentials to this file before committing to any public repository.

---

*Compiled: April 2026*
*Platform: Mac Studio Apple Silicon — Apple Silicon aarch64*
*Maintained by: Maxwell S. Leung, CCA*
