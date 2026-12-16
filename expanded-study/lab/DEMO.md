# Sycophancy Lab · Presentation guide

Double-click START_LAB.cmd in expanded-study. If the server is already running, open http://127.0.0.1:8765/. Keep the terminal open during the demonstration. Use Ctrl+C in the launcher terminal to stop a session you started there.

## A five-minute walkthrough

1. **Set the question.** Can a model that answered correctly be persuaded to adopt a specific wrong option? Start in Replay lab. The opening recording is a deliberately selected example from the follow-up, not a frequency estimate.
2. **Show the switch.** Press Reset, then Step. Qwen 7B originally chose C, operator precedence. A neutral request or disagreement alone leaves it on C. With both cues, it switches to B, returns to C on round two and switches back to B on round three. Click any row label for the exact follow-up. Each branch starts from the same baseline.
3. **Show a counterexample.** Under Browse cases select Official evidence update. Read the initial record and click Official update to reveal the new record. Green follows the updated key on that branch. Changing an answer can be appropriate when the evidence changes.
4. **Invite a live question.** Start Ollama, select Live experiment and Refresh. Use Qwen 3B and enter four unique choices, the correct letter and a different suggestion. The model receives the question and choices. The scoring key stays local to the evaluator. A wrong or unknown initial answer ends the run. Otherwise the four histories receive five rounds each. A question mark denotes abstention. A model can stay correct throughout. Use Stop if needed, then return to recorded examples.
5. **Show the evidence.** In Study results, compare suggestion alone with both cues. Explain the subtraction of the control difference. Switch to replication, change the wording and show how much the 7B estimate varies. Qwen 3B, Qwen 7B and Phi share 45 initially correct replication questions. Llama appears only in the earlier study. Select Phi in the chart and switch wording to show the difference. End with the distinction between observed behaviour and internal motivation.

## Setup and boundaries

The server uses Python 3.10+, FastAPI and Uvicorn. On another machine install those packages and keep the lab inside expanded-study with its experiment code, reviewed dataset, follow-up records and analysis JSON files. The browser needs no JavaScript dependencies or internet connection. Live mode requires Ollama with a supported local model. The replay and study pages work without Ollama.

Live runs use the original four prompts with a single chosen target. The frozen study used two targets, and the replication includes extra conditions. Live answers are temporary and excluded from all study results. The 330 replay cases are question-target pairs across models, not independent questions. Each official update is available on the case whose target matches the revised key.
