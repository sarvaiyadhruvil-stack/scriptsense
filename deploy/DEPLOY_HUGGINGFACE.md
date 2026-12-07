# Deploying ScriptSense to Hugging Face Spaces (free, one URL)

This deploys the **whole app as one service**: the FastAPI backend serves the built React
frontend and the AI-writing API together, so you get a single public URL. The 710 MB model is
**not** in Git — it lives in a Hugging Face *model repo* and is downloaded when the app starts.

Results are identical to local (same model). On the free CPU Space, inference is a bit slower
than your GPU, but the predicted class and probabilities are the same.

---

## What you need
- A free **Hugging Face account** → https://huggingface.co/join
- Your trained model folder on this PC:
  `C:\Users\Dhruvil\scriptsense_data\artifacts\runs\deberta_multitask_35pct_s1_local\best`

---

## Step 1 — Commit and push the deployment files to GitHub
I added: `Dockerfile`, `.dockerignore`, `backend/app/deploy.py`, `deploy/`, and an updated
`README.md` (it carries the Space config at the top). Push them:
```
git add -A
git commit -m "Add Hugging Face Spaces deployment (Docker, single service)"
git push origin main
```

## Step 2 — Upload the model to a Hugging Face model repo
Install the CLI and log in (paste a token from https://huggingface.co/settings/tokens — make a
**Write** token):
```
pip install -U "huggingface_hub[cli]"
huggingface-cli login
```
Create a model repo and upload the model folder's **contents**:
```
huggingface-cli repo create scriptsense-model --type model

cd "C:\Users\Dhruvil\scriptsense_data\artifacts\runs\deberta_multitask_35pct_s1_local\best"
huggingface-cli upload <your-hf-username>/scriptsense-model . . --repo-type model
```
(The upload is ~710 MB — it takes a few minutes. When done, you can open
`https://huggingface.co/<your-hf-username>/scriptsense-model` and see `encoder/`, `heads.pt`,
`calibration.json`, `tokenizer/`, `model_meta.json`.)

## Step 3 — Create the Space
1. Go to https://huggingface.co/new-space
2. **Owner:** you · **Space name:** `scriptsense` · **License:** your choice
3. **Space SDK:** choose **Docker** → **Blank**
4. **Hardware:** the free **CPU basic** (16 GB RAM) is enough.
5. Create the Space.

## Step 4 — Set the Space's variables and secrets
In the Space → **Settings** → **Variables and secrets**, add:

| Name | Type | Value |
|---|---|---|
| `MODEL_REPO` | Variable | `<your-hf-username>/scriptsense-model` |
| `JWT_SECRET` | Secret | any long random string |
| `MONGO_URI` | Secret | *(optional)* a MongoDB Atlas connection string, for persistent data |

Without `MONGO_URI` the app uses a built-in file store that resets when the Space restarts —
fine for a demo. For permanent data, create a free cluster at https://www.mongodb.com/atlas and
paste its connection string (ending in `/scriptsense`).

## Step 5 — Push the code to the Space
Add the Space as a second git remote and push (replace the URL with your Space's):
```
git remote add space https://huggingface.co/spaces/<your-hf-username>/scriptsense
git push space main
```
When Git asks for a password, paste your **Hugging Face token** (not your password).

## Step 6 — Watch it build
Open the Space and click the **Logs** / **Building** tab. The first build takes ~5–10 minutes
(it installs PyTorch, builds the frontend, then starts the server). When it says the model is
ready and the server is running, open the Space URL:
```
https://<your-hf-username>-scriptsense.hf.space
```
Register an account on the live site and analyse a document — you'll get the same report as local.

---

## If the build fails
Copy the red error lines from the **Logs** tab and I'll fix them. Common ones:
- A dependency version — I pin them in `deploy/requirements-deploy.txt`.
- The model didn't download — re-check that `MODEL_REPO` matches your model repo exactly.
- Out of memory — make sure you're on a Space with at least 16 GB RAM (free CPU basic is fine).

## Notes
- **OCR for images** is disabled in this deployment (it needs an extra system package). PDF,
  DOCX, and TXT work. Add `tesseract-ocr` to the Dockerfile later if you need image OCR.
- The model downloads on each cold start (~1–2 min). The Space sleeps when idle on the free
  tier and wakes on the next visit.
