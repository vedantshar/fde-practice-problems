import subprocess, tempfile, os
SCRATCH = tempfile.mkdtemp(prefix="agent_llm_")   # run outside the project so no project instructions leak in
def ask(prompt, model="haiku"):
    # --tools "" switches every tool off: the model can only write text
    r = subprocess.run(["claude","-p","--model",model,"--tools",""], input=prompt, capture_output=True, text=True, cwd=SCRATCH, timeout=180)
    return r.stdout.strip()
