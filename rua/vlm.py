"""A vision model as a second opinion. It only sees a picture, never simulator state, and its answer never decides an episode."""
import cv2
from .llm import ClaudeCLI
SYSTEM = "You check robot results from one photo of a table. Judge only what the photo shows. Start your answer with exactly one word, YES, NO or UNSURE, then give one short reason."

def ask_image(im, question: str, model="claude-haiku-5-5") -> tuple[str, float]:
    ok, b = cv2.imencode(".jpg", im[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92]); c = ClaudeCLI(SYSTEM, model, "low")
    try: return c.ask(str(question)[:600], [b.tobytes()]).strip(), c.cost
    finally: c.close()

def verdict(text: str):
    """True, False or None for unsure."""
    w = text.strip().split()[0].strip(".,:;*").upper() if text.strip() else ""; return {"YES": True, "NO": False}.get(w)
