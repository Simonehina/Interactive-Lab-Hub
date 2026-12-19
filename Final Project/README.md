# Flutter

**Members:** Simin Xu (sx333, Simonehina). Solo project: I did the concept, code, CAD, fabrication, testing and documentation.

Flutter is a desk companion for working with Claude Code. I wanted to answer a permission request without digging through terminal windows, and I wanted to take breaks even when I was deep in a task. The final build uses two illuminated buttons, a spot for my keys and a touch board. It has no screen.

Both buttons pulse when a request needs a decision. Green approves the request and red declines it. Picking up my keys tells Flutter I’m leaving. When I’m back at my desk, a fluttering sound and a pulsing green light remind me to take a break after 50 minutes. A tap on any pad gives me ten more minutes. After user testing I added a web page that says in words what the lights mean, and a nightly digest of my class notes that an NFC sticker opens on my phone.

![The finished Flutter: the desk base with the key lock, and the Pi dock lid with the green and red buttons and the touch board](images/finished_device.jpg)

Demo video of the finished device (edited, with captions): [https://youtube.com/shorts/GvXdUW-djQE](https://youtube.com/shorts/GvXdUW-djQE)

Uncut recording: [https://youtu.be/qIOlUqp56RM](https://youtu.be/qIOlUqp56RM)

[Project plan](#1-project-plan) · [Hardware tests](#2-functioning-project) · [Design process](#3-documentation-of-design-process) · [User testing](#user-testing) · [Files](#4-archive-of-code-and-design-files) · [Videos](#5-video) · [Reflections](#6-reflections-on-process)

## 1. Project plan

### Topic and motivation

I run several AI coding agents at the same time. Three things kept going wrong. I lost track of which agent was waiting for my approval, so a task would sit idle until I happened to notice. Every approval meant switching back to a terminal window and breaking what I was doing. And while the agents worked, I sat for hours without moving. I wanted a physical object on my desk that keeps an eye on the agents for me and that I can answer with my hands, so the AI's state lives in the room instead of in a hidden window.

### User experience

**At my desk.** When I put my keys over the proximity sensor, Flutter plays a greeting and starts a work session. A steady green light means a task is running. A steady red light signals an error.

**A decision.** When a permission request arrives, the Mac plays a short alert and both buttons pulse. Green allows the requested action. Red denies that action. If several requests are waiting, the buttons answer the oldest one first. I can still check the command in the terminal when I need more context. After 60 seconds without a response, Claude Code falls back to its usual prompt.

**A break.** After 50 minutes, only the green light pulses. The speaker plays a fluttering sound every three minutes while the reminder is active. I can tap any pad on the MPR121 board to postpone the reminder for ten minutes. Each pad plays a different piano note.

**Leaving and returning.** When I take my keys away for three seconds, both lights stay on for five seconds and a wind chime plays. Waiting requests return to the terminal. The buttons stop accepting decisions until I put my keys back. One second of steady detection starts a new session.

### Plan, parts and fall-back

My concept was due Nov 9 and the revised concept (after feedback) on Nov 11; the [revised concept](concept.md) records the timeline, parts and fall-back plan. The timeline I followed: Nov 16–30 build the core loop (Mac hook → Pi → button → Mac) and test it in simulation; Dec 1 functional check-off on the real Pi; Dec 1–6 add the camera, butterfly, key lock and joystick and design the enclosure; Dec 7 final presentation; Dec 14 write-up.

Parts in the earlier plan: Raspberry Pi 5, Adafruit Mini PiTFT, SparkFun Qwiic buttons (red and green), SparkFun Qwiic joystick, Adafruit seesaw rotary encoder (key lock), MPR121 touch sensor with copper foil, Servo pHAT with a 9 g servo, Logitech C270 webcam, speaker, Qwiic cables, PLA prints and 3 mm acrylic.

Fall-back plan: if the hook could not wait for an answer from the Pi, the buttons would type into the terminal instead; if gestures were unreliable, the buttons would stay the main input; if the printed butterfly failed, a simpler single-servo butterfly would replace it. Two of these fall-backs were actually used (see section 3), and in the end I simplified the whole device (step 9 in section 3).

Parts in the final version: Raspberry Pi 5, SparkFun Qwiic buttons (red and green), APDS-9960 proximity sensor (keys), MPR121 touch sensor, speaker, Qwiic cables, PLA prints. After user testing (Dec 18): an NFC sticker for my phone.

**Revised plan for the final design (Dec 15).** The brief asks for a new concept plan when the design changes, so here is the plan for the final version, written when I rebuilt Flutter on Dec 15 (the reasons are in step 9 of section 3).

- **Goal:** keep the three ideas of the concept (answer my AI tasks from the desk, know when I am at my desk, remind me to take breaks) with only the parts I had working reliably.
- **What changed:** the screen is replaced by the button lights and sounds; the turning key lock is replaced by a distance sensor that the keys lie on; the moving butterfly is replaced by a fluttering sound, the pulsing green light and the touch sensor; the camera, joystick and NFC stickers are not part of the final version.
- **These were planned fall-backs.** The concept already said: "If the key cylinder doesn't turn the encoder reliably, the proximity sensor in the slot will detect whether the key is in", and "If seat detection with the webcam is unreliable, touching the butterfly will be the only way to respond to the reminder." The final version is those two fall-backs, plus dropping the screen.
- **Timeline:** Dec 15 rewrite the Pi program and test it in simulation; Dec 16 test every feature on the Pi with a test script and record the demo; then user testing with people (section 3) and the write-up.
- **Fall-back for the final version:** every part is optional in the code. If the key sensor is unplugged, Flutter treats me as always at my desk; if the touch sensor is missing, the reminder still plays and stops on its own when I take my keys; if the speaker fails, the lights still show every state; if the Pi is off or unreachable, Claude Code asks in the terminal as usual.

## 2. Functioning project

### Final build · Dec 16

The final device uses a Raspberry Pi 5, two Qwiic buttons, an APDS-9960 proximity sensor, an MPR121 touch board and a USB speaker. The lights distinguish an approval request (both pulse) from a break reminder (green pulses alone). The task alert comes from the Mac hook. The Pi’s USB speaker plays the greeting, chime, piano notes and break reminder by default.

### Hardware tests · Dec 16

On Dec 16 I tested the final version on the Pi with a step-by-step test script ([pi/full_test.py](pi/full_test.py)) that sends test requests from the Mac and checks how the Pi reacts:

- The green button approves a waiting request, and the answer reaches the Mac.
- The red button rejects it. In the first run I pressed green by mistake; a separate red-only test got "deny" back on the Mac.
- When a task fails the Pi switches to the error state (red light), and while tasks run to the running state (green light). The script checked the states; I didn't check these two lights by eye.
- Taking the keys off the sensor is detected after 3 seconds. While the keys are gone, a waiting request goes straight back to the terminal and both buttons are ignored.
- Putting the keys back is detected after 1 second, and the work timer starts again. The key sensor reads 150–255 with keys on it and 28–38 without, so it switches at 100 (keys on) and 60 (keys off).
- Every touch pad I tried (1, 2, 3, 4, 7, 8, 9 and 10) registered and played its note.
- The break reminder fired on time (with a 1-minute test timer) and the green light pulsed. Touching a pad snoozed it for ten more minutes and the pulsing stopped.

The [demo video](#5-video) shows keys off, keys back, the touch pads, the break reminder and the snooze on the real device. It leaves out two things: approving and rejecting with the buttons, which is in the check-off video and was checked again on the final build by the test script above; and the real 50-minute wait, because the demo and the tests use a 1-minute timer (`FLUTTER_BREAK_MIN`) so the reminder can be filmed. Nothing else changes.

### After user testing · Dec 18: a desk page and a class-notes digest

Both changes come from the two participants' feedback ([User testing](#user-testing)). They are software only, so the device itself is unchanged.

**Desk page (User 1: not intuitive).** The Pi now serves a page at `http://<pi>:8765/` that I can open on the Mac or my phone. It says in words what the lights say: whether a request is waiting and exactly what green will approve (for example "Bash: npm test"), whether tasks are running, how long until my break, and a legend of every light pattern. During a break reminder it also has a "10 more minutes" button. Approving and rejecting stay on the physical buttons, so the desk is still the quick way to answer; the page is where a first-time user learns what the lights mean. Lights and page come from the same state in the code (`mode()` in [flutter_pi.py](pi/flutter_pi.py)), so they can't disagree.

**Class-notes digest (User 2: make it more useful).** Every night at 3:00, [mac/flutter_notes.py](mac/flutter_notes.py) reads the class notes I changed that day (one folder per course), asks Claude Code to organize them and sends the digest to the Pi. In the morning, when I put my keys down, Flutter plays a short "notes" sound after the hello. An NFC sticker on the desk opens `http://<pi>:8765/notes` on my phone: what each class covered, my notes organized, what I must remember, terms with their definitions, and what to review. I chose a sound instead of a new light pattern, because User 1 already found the lights hard to read. If Claude isn't available, the script still makes a simple digest from my headings and marked lines; if the Pi is off, the digest waits on the Mac. Setup: [pi/README.md](pi/README.md#class-notes-digest) and [mac/nfc_shortcuts.md](mac/nfc_shortcuts.md).

<img src="images/desk_page.png" width="260" alt="The desk page on a phone: a request is waiting, green approves Bash: npm test, and a legend of the light patterns"> <img src="images/notes_page_sample.png" width="260" alt="The class-notes page on a phone with the sample notes: must remember, my notes organized, terms and what to review">

*Left: the desk page while a request waits. Right: the notes page, laid out with the sample notes in [testing/sample_notes/](testing/sample_notes/) (test data, not a real digest).*

**Tested so far (Dec 18, in simulation):** with `flutter_pi.py --sim`, a request shows on the page and the simulated green button answers it ("allow" reached the sender); the page's button snoozes a break reminder; a digest from the sample notes reaches the Pi and shows on `/notes`; the "notes" sound plays after the hello only while the newest digest is unread; when the Pi is off, the digest waits on the Mac and is sent on the next run. Not yet tested: on the real Pi and with participants (Round 2 below).

**Other code improvements.** The hook no longer calls the Pi before every tool (that check only served the earlier gesture control), so a missing Pi can't slow Claude Code down. The Pi rejects oversized or malformed requests, and with `FLUTTER_TOKEN` set, the pages and the notes need the token, so other people on the same Wi-Fi can't read them.

### Earlier prototype · Dec 1 check-off

The [check-off video](https://youtube.com/shorts/NTUBmtU2kDk) shows the earlier screen and the Mac → Pi → button → Mac approval loop. That screen listed tasks and changed color. The camera, gesture controls and moving butterfly belonged to this stage. I tested the rotary key lock, joystick and NFC commands in simulation. The [earlier code](pi/earlier_version/) is archived separately.

## 3. Documentation of design process

### First sketches and notes

My first hand sketch of Flutter:

![My first hand sketch](images/first_sketch.jpg)

### How the idea developed

**1. A traffic light for my AI (Nov 9).** My first idea was a small machine hung on the MacBook that shows the state of my AI coding tasks with a red / yellow / green light, with a screen that lists several tasks at once, and that can be detached. Next to it I wanted something mechanical and cute: a 3D-printed butterfly that flaps its wings, whose mood would change with the weather and temperature. I was also curious about NFC, but wasn't sure I could add it.

**2. Keys, stickers and a laptop stand (Nov 11).** When I checked my toolkit I changed several things. A whole Pi hanging on the laptop lid is too heavy, so the idea became a laptop stand that holds the Pi in its base, with only a small light hung over the screen. I added key detection, because I wanted the device to know when I leave. NFC on the keys would need the keys to lie exactly on a reader, and keys are small and metal, so I chose a vertical key slot with a distance sensor, which also works with key rings and charms. For NFC I kept the phone side instead: stickers that start iPhone Shortcuts (focus, AI status, bedtime). When the keys are taken out, I didn't want a plain green light; all lights turn on for five seconds with a wind chime, like a chime by the front door, and then everything goes into power saving. I dropped the weather: the butterfly would instead watch how long I have been at the computer and flap gently to tell me to move. The stand would be acrylic only.

**3. Teacher feedback: "what can people do back to the device?" (Nov 11).** The feedback on my concept was that both parts were rich on the computer → human side, but people had little way to answer. So I gave every output a matching input. Waiting tasks are approved with a green button and rejected with a red one, right on the device, instead of switching windows. The butterfly moved onto the side of a vase-shaped pen holder; touching its wings snoozes the reminder, and it only stops when I actually leave my chair. The key slot became a lock: insert the key and turn it to switch the whole device on, turn it back to switch it off. I also wanted to show a gesture to the camera to stop a task. I rejected two other ideas: blowing on the butterfly (I sit too far from it) and "releasing" a task like a butterfly (not intuitive). Later I added a joystick to pick a task on the screen.

**4. Core loop and check-off (Nov 29 – Dec 1).** I built the core loop first: a Claude Code hook on the Mac, a small server on the Pi, the screen and the two buttons, tested in simulation and then on the Pi. At check-off I had no resistors for the red / yellow / green LEDs, so the state moved onto the Mini PiTFT screen and the lights inside the Qwiic buttons (the LEDs remain an option). The screen's own buttons sometimes fired by themselves; turning on their pull-up resistors fixed it. Thumbs up / thumbs down worked on the Pi after tuning (approve in about 3–15 seconds), and the butterfly servo flapped on touch.

**5. Faster beats clever (Dec 2).** Gestures worked, but waiting several seconds for the camera felt slow next to pressing a button, so the camera's default job became presence only: is someone in the seat? Gestures stay available as an option. I also wanted the butterfly to feel more poetic and less like a gadget: a simple line skeleton covered with silk. The desk base got a tray for notes, a pen seat and a key socket.

**6. The butterfly, over and over (Dec 2 – Dec 7).** Version 1 had gear-driven wings. I wasn't happy with its wing shape, so version 2 used thin line-loop wings in the style of a minimalist butterfly I liked, with two gears so both wings move together. The printed version 2 failed on the printer about an hour before the presentation. Using the fall-back plan, I laser-cut a flat acrylic butterfly that sits directly on the servo horn and turns back and forth, so no gears are needed.

![Butterfly v1](cad/preview_butterfly_v1.png)
![Butterfly v2](cad/preview_butterfly_v2.png)

[Acrylic butterfly cutting file](laser/butterfly_acrylic_v1.svg) · [Assembly drawings for the earlier mechanism](assembly_guide/README.md)

**7. Sound, and cutting to the core (Dec 7).** I experimented with different Mac sounds for completion, permission requests and errors. The hook selects a completion tone from a small set using the project folder name, so two projects can share a sound. A friend's project made me rethink how integrated Flutter is: it records his day and passes the important parts to his AI, so the AI knows what already happened in real life. That pushed me to think of Flutter as the physical part of my AI's "harness": it tells me what the AI is doing, and it could tell the AI what I am doing (whether I am at my desk, what I already approved). For the presentation I decided to cut back to what was solid: the screen, the green and red buttons and the sounds, without the butterfly.

**8. Why the prints failed, and one shell for everything (Dec 7 – Dec 14).** The printed parts kept failing as "spaghetti". The cause turned out not to be the model: my sliced files started with a generic printer start-up routine instead of Bambu's own, so the printer never levelled the bed or pressed the first layer onto the plate. The files were re-sliced with the correct start-up code, brims, a slower first layer and slower walls (see [print/README.md](print/README.md)). In parallel I started designing a stacked, laser-cut acrylic shell that holds every part (Pi and screen, buttons, joystick, key lock, butterfly servo, sticky notes and a twisted pen vessel), so nothing large has to be 3D printed.

<img src="images/failed_print.jpg" width="340" alt="Loose white filament on the build plate and a strand hanging from the nozzle">

*Dec 14. A failed print left loose filament on the build plate. The next image shows the alternative enclosure design.*

![Rendering of the proposed laser-cut shell](laser/shell_v1/render.jpg)

With the corrected start-up code the parts printed. All the printed parts before assembly: the desk base with the key lock (left), the Pi dock and its lid (right), and the butterfly gears, wings and stand.

![All the printed parts](images/printed_parts.jpg)

The assembled device is in the photo at the top of this page. Later I also designed a small laser-cut acrylic storage box that fits the offcuts I had (three versions in [laser/](laser/), the last one in [laser/storage_box_v3/](laser/storage_box_v3/README.md)).

**9. A simpler Flutter that actually runs (Dec 15 – Dec 16).** When I assembled the printed parts, several things failed. The butterfly cradle left no room beside the servo for its cable, so the servo could not be mounted properly and the wings only turned in an odd, jerky way. This is the version my first two participants tried ([User testing](#user-testing)). The rotary encoder for the key lock went missing. And the screen turned out to be basically unusable in the final build. Instead of reprinting and rebuilding again, I rebuilt Flutter around the parts I had working: the two buttons, the speaker, the APDS-9960 and the MPR121. Each lost feature has a simpler replacement that keeps the same idea:

- The turning key lock became a distance sensor that my keys lie on, close to my idea from Nov 11 (step 2). Putting the keys down is as clear a signal as turning them, and it needs no moving parts. The sensor has to see the keys (or their absence) for a moment before it counts, so a hand passing over it doesn't switch the device off.
- The screen became light and sound. The buttons were already lit, so they now carry the whole state: both pulse when a task waits for me, red when one failed, green while tasks run. Each event also has its own sound.
- The moving butterfly became a sound and a touch. The break reminder is a soft fluttering sound and a pulsing green light, and tapping the touch board gives me ten more minutes, as in the teacher feedback from step 3 (every output has an input). At first I gave the touch sensor's pads different jobs, but the pads are small and easy to mix up, so every pad now does the same thing. To keep touching it playful, each pad plays its own piano note first, from a pentatonic scale so any pads played together sound good.
- The camera and gestures were already optional after step 5; the final version doesn't need them. Whether I am at my desk now comes from my keys, which is simpler and more private than a camera.

The code of the earlier version is kept in `pi/earlier_version/`, so nothing was thrown away.

### What I would do next

**Prototype one wing and the gear pair separately.** I’d move a single organza wing by hand to check whether the fabric catches near the hinge. On a separate test base, I’d adjust the spacing between the two gears and turn them through a full cycle before attaching the wings.

**Check cable clearance.** I’d mark the cable path on a cardboard mock-up, then check that I can seat the servo, close the lid and reach the connector without tugging on the wire.

**Carry the desk state over to the Mac.** The key sensor already tells Flutter when I leave. The next step would be to route approval requests to my phone while I’m away. I would also try a small status file that records whether I’m at the desk, how long I’ve been working and which requests I’ve already answered.

### User testing

I tested Flutter with two people who had not used it before. I wanted to know whether someone seeing it for the first time could tell what the device was asking for, and what to do back.

#### Round 1 · The first 3D-printed version (User 1 and User 2)

Both participants used the first version I designed: the printed desk base and Pi dock with the green and red buttons, and the 3D-printed butterfly that was meant to flap as the break reminder.

**The butterfly.** The wings turned in an odd, jerky way instead of opening and closing smoothly. The cause was in my design, not the code: I had left room for the servo's body but not for its cable, which comes out of the side and needs space to bend. The servo could not sit properly, and the mechanism could not support a smooth movement. Instead of a gentle reminder, the movement drew attention to itself.

**User 1** found the device not intuitive to use. My reading is that without a screen or labels, the meaning of each light and sound has to be learned, and nothing on the device says what a waiting request actually is.

**User 2** suggested that Flutter could organize my daily class notes: when the summary is ready, the green light turns on, and before bed I can read the day's summary. This would make Flutter useful beyond approvals and breaks.

#### Between rounds · What I changed

1. **A simpler device.** Because the butterfly could not move reliably, I simplified Flutter so that every function works without the extra visual elements (step 9 in section 3). The moving butterfly became a fluttering sound, a pulsing green light and the touch board for snoozing. This is the version in section 2 and the demo video.
2. **A desk page, for User 1.** A web page that says in words what the lights mean and what green will approve ([section 2](#after-user-testing--dec-18-a-desk-page-and-a-class-notes-digest)).
3. **A nightly class-notes digest, for User 2.** Claude Code organizes my notes while I sleep; in the morning a short sound tells me it's ready and an NFC sticker opens it on my phone. I changed two things from User 2's idea: a sound instead of the green light, because green already has two meanings and User 1 found the lights hard to read; and the morning instead of bedtime, so the digest can include everything I wrote that day.

#### Round 2 · Plan for the simplified version

New participants will try the simplified version with the three tasks below, first without the desk page and then with it. For each task I will note what they try first, whether they need a hint, and how they explain the feedback. This round checks two questions from Round 1: is the simplified version easier to understand (User 1's feedback), and does the desk page help someone read the lights? If people press green during a break reminder, I will also add a small "Tap for 10 more minutes" label beside the touch pads. Last, I will ask each person to tap the notes sticker and tell me what they would remember from the page.

| Moment | Task prompt | What to look for |
|---|---|---|
| A request is waiting | "You want this task to continue. What would you do?" | Where the person looks first, which control they try, whether they need a hint. |
| Leaving the desk | "Take your keys with you, then come back and settle in." | Where the keys go on return and what they think the chime and greeting mean. |
| A break reminder | "You want a little more time to finish your work." | The first action after the sound, whether they find the touch board, how they know the reminder stopped. |

[Facilitator prompts and observation sheet](testing/README.md) · [Participant video status](#5-video)

## 4. Archive of code and design files

| Folder | What is in it |
|---|---|
| [concept.md](concept.md) | The revised concept plan (Nov 11) |
| [pi/](pi/) | Pi program (final version). `flutter_pi.py` runs the HTTP server, the AI tasks, keys, touch, break reminder, lights and sounds; `hardware.py` drives the parts and skips whatever isn't plugged in; `parts_test.py` checks every part; `key_test.py` shows the key sensor's readings for tuning; `full_test.py` tests every feature step by step from the Mac; `web.py` serves the desk page and the class-notes page (added after user testing); `start.sh` starts Flutter. `earlier_version/` has the code with the screen, camera, joystick, key lock and servo butterfly. Setup and wiring: [pi/README.md](pi/README.md). |
| [mac/](mac/) | `flutter_hook.py` is the Claude Code hook (also plays the task sounds); `settings_snippet.json` is the hook configuration for `~/.claude/settings.json`; `flutter_mac.py` is optional: it tells the Pi how long I've used the Mac, and plays Flutter's sounds on the Mac when `FLUTTER_SPEAKER=mac`; `flutter_notes.py` makes the nightly class-notes digest and sends it to the Pi, and `install_notes.sh` runs it every night with launchd (added after user testing); `nfc_shortcuts.md` sets up the NFC stickers, including the one that opens the notes. |
| [testing/](testing/) | User-testing materials: the facilitator prompts and observation sheet ([testing/README.md](testing/README.md)) `request.py`, which sends one harmless practice request to Flutter without running any real command; and `sample_notes/`, two short notes for trying the digest |
| [cad/](cad/), [stl/](stl/) | Python CAD scripts (they generate the STL files) and renders, for the butterfly, desk base, Pi dock, key lock and shell |
| [print/](print/) | Sliced Bambu files (H2S and X1C) and how they were sliced: [print/README.md](print/README.md) |
| [laser/](laser/) | Laser-cut files: the acrylic butterfly, the stacked acrylic shell, with assembly steps in [laser/shell_v1/README.md](laser/shell_v1/README.md) (red = cut, blue = engrave), and the acrylic storage box (`storage_box_v1`–`v3`) |

Wiring (final version): everything is on one Qwiic / I2C chain from the Pi. Red button 0x6F, green button 0x6E (both ship as 0x6F; change the green one once with `set_button_address.py`), APDS-9960 0x39 (facing up, the keys lie on it), MPR121 0x5A (any pad). The speaker is a USB speaker on the Pi, at 15% volume (`FLUTTER_VOLUME`); with `FLUTTER_SPEAKER=mac` the Mac plays the sounds instead.

Before enabling the hooks, replace the example path in [settings_snippet.json](mac/settings_snippet.json) with the absolute path to your own copy of [flutter_hook.py](mac/flutter_hook.py).

To run it: copy `pi/` to `~/flutter` on the Pi and run `bash ~/flutter/start.sh`. On the Mac, put the Pi's address (for example `http://192.168.1.123:8765`) in `~/.flutter_pi`, add the hooks from `mac/settings_snippet.json` to `~/.claude/settings.json`, then use Claude Code as usual. The sounds play from the USB speaker on the Pi; `python3 mac/flutter_mac.py` is optional (it tells the Pi how long I've used the Mac, and plays the sounds on the Mac with `FLUTTER_SPEAKER=mac`). `python flutter_pi.py --sim` runs the whole system on a laptop with typed commands instead of hardware. The desk page is at `http://<pi>:8765/`; for the class-notes digest, follow [pi/README.md](pi/README.md#class-notes-digest).

## 5. Video

Demo video of the finished device (edited, with captions): [https://youtube.com/shorts/GvXdUW-djQE](https://youtube.com/shorts/GvXdUW-djQE)

| Time in the edited demo | Interaction |
|---|---|
| 00:04 | I take my keys. Flutter plays a chime and turns on both lights briefly. |
| 00:14 | I put the keys back. Flutter greets me and restarts the work timer. |
| 00:18 | I tap different pads to play different notes. |
| 00:31 | The break reminder sounds and the green button pulses. I shortened the work timer to one minute for this demo. |
| 00:45 | I tap a pad to postpone the reminder for ten minutes. |

Uncut recording: [https://youtu.be/qIOlUqp56RM](https://youtu.be/qIOlUqp56RM)

Functional check-off video: [https://youtube.com/shorts/NTUBmtU2kDk](https://youtube.com/shorts/NTUBmtU2kDk)

**Participant testing.** I operated Flutter in all three videos above. The participant video will be linked here. The [user testing section](#user-testing) describes both participants' feedback, what I changed and the next round.

## 6. Reflections on process

I could picture exactly how I wanted the butterfly to move. I wanted the wings to open and close together, just enough to catch my eye while I was working. What I had a much harder time picturing was how the two gears underneath would make that happen. I had very little experience designing gears, especially figuring out how far apart to place their centers so the teeth could mesh and turn freely. I wish I’d tested that small part of the mechanism on its own before spending so much time refining the shape of the wings.

I’m still curious about using organza for the wings. I’d keep the thin outline I liked in the second design and stretch a piece of organza across the open space inside it. I’d like to see how the fabric catches the light as the wing tilts. If a small movement is enough to make the whole wing shimmer, the butterfly could give me a gentle reminder to take a break with a much shorter stroke.

The detail that stopped me from mounting the servo was its cable. When I designed the desk enclosure, I’d made room for the body of the servo and forgotten that the wire comes out of the side and needs space to bend. I could have caught that with a piece of cardboard and the actual servo. Next time I’ll plug everything in, lay out the wires and try closing the lid before I commit to a print.

## 7. Group work distribution

Solo project; all of the work is mine.

**AI disclosure:** Claude (Anthropic's AI assistant) collaborated with me on the code, CAD and print files, and the structure of this write-up. I used OpenAI Codex to check the documentation against the code, organize the testing plan and prepare the observation materials.
