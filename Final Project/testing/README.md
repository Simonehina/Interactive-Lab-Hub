# Flutter · Observation sheet

Use this sheet to review an existing recording or run a follow-up. Keep raw notes, names and media outside the public repository. Obtain permission to record and separate permission to publish. Frame hands, the controls and the keys. Hide terminal contents and identifying details.

## Reviewing a clip

Start with a single moment. Note the file and timestamp, describe what is visible, then add the participant’s own explanation if audible. Leave the round unassigned until you can identify the build. “Not visible” is different from “did not happen.”

| Clip and time | Round / ID | Cue | First action | Help offered | Outcome | Verbatim words or labeled paraphrase |
|---|---|---|---|---|---|---|
| | | Request | | | | |
| | | Keys away / back | | | | |
| | | Reminder | | | | |

## Running a follow-up

Aim for 2–3 first-time users in the first round and 1–2 new users in the second. Use the same device placement, prompts and timer in both rounds. Keep this sheet out of sight. Skip any step the person wants to skip.

1. Start with the keys in place. Say “You’re working at this desk. Tell me what you notice as you go.” Send one simulated request. Ask the person to let the task continue. Observe before offering any help.
2. Send another request. Say “This time you want to refuse the request.” Record the first action even if they later change their mind.
3. Ask the person to take their keys, leave the desk and return. Record where the keys land and what the person says the sounds mean. Wait for the greeting before starting the break trial.
4. Once the reminder starts, say “You want a little more time to finish your work.” Observe the first action. Ask “What do you think changed?” and “Was anything unexpected?”

### Sending a harmless request

Use a quiet test session with no active Claude Code tasks. If restarting for a one-minute test, finish any active requests first. On the Pi, run `FLUTTER_BREAK_MIN=1 bash ~/flutter/start.sh`. Restart with `bash ~/flutter/start.sh` after testing to restore the normal timer.

On the Mac, from the **Final Project** directory, run the following command once per trial. It uses the same Pi address and optional token as the hook. A sound plays on the Mac if enabled. No tool command runs. Keep the terminal out of the participant’s view.

```bash
python3 testing/request.py
```

The time measures the request round trip, including network latency. Use the recording to time the first visible reaction. A timeout alone cannot tell you why the participant did not respond. The hardware diagnostic `pi/full_test.py` gives away the controls, so reserve it for setup.

## Comparing rounds

Write down one observed obstacle, the one change made to address it and how you will recognize an improvement. Keep a before/after photo. Compare the same task across both rounds, reporting the number of people who tried it, completed it without help, needed help or did not finish. Note any change in conditions and any unresolved confusion. Only use percentages with the underlying counts.
