# Final Project Plan

*Revised concept. This replaces the concept I submitted on Nov 9. The feedback was that the old design only went from the computer to the person, so every part now has a way for the person to respond and change the system. The butterfly no longer reacts to the weather; it now sits on a pen holder and reminds me to take breaks. I added a key lock that turns the device on and off, and the device became a laptop stand instead of a box clipped onto the laptop.*

## 1. Name of team/project

**Flutter: a laptop stand for my AI tasks, my breaks, and my keys**

## 2. Team

Solo project: Simin (Simone) Xu, sx333. I will do all the technical work (hardware, code, laser cutting, 3D printing), the user testing, and the documentation myself.

## 3. Big idea

I run several AI coding agents on my MacBook at the same time. I lose track of which one is waiting for me, I sit for hours without moving, and I sometimes leave home without my keys. Flutter is a laptop stand that keeps track of all three, and I can answer it directly instead of switching windows.

The stand is a low platform under the MacBook with a side wing next to the keyboard. The wing holds the Raspberry Pi, a small screen, the buttons and a joystick, a vase-shaped pen holder with a butterfly on its side, and a key lock. A small light hangs over the top of the MacBook screen, and a webcam watches my hands and whether I am in my seat.

**AI tasks**
- *Device → me:* The hanging light has red, yellow, and green LEDs. Green means a task is running, yellow means a task is waiting for my approval, and red means a task has stopped with an error. The screen lists each task and its status. Status comes from the coding tools' event hooks on the Mac, which send a message to the Pi over Wi-Fi.
- *Me → device:* When the light turns yellow, I press the green button on the stand to approve the task or the red button to reject it, and the task continues on the Mac without me switching windows. When several tasks are running, I move the joystick up and down to pick one on the screen, so the buttons apply to that task, and I press the joystick down to bring that task's window to the front on the Mac. I can also answer with a hand gesture to the webcam: thumbs up approves, and a middle finger (or thumbs down) stops the task.

**Butterfly pen holder**
- *Device → me:* A small script on the Mac reports how long I have been using the computer without a break. After a long stretch, a servo makes the butterfly on the pen holder flap its wings slowly and gently, as a reminder to get up and move.
- *Me → device:* The butterfly only settles down when the webcam sees that I have actually left my seat, and it gives a small flap to welcome me back. If I can't take a break yet, I touch the butterfly (copper foil connected to a touch sensor) to ask for ten more minutes. It folds its wings slowly, as if a little disappointed.

**Key lock**
- *Me → device:* I insert my key into a slot in the stand, and the key ring hangs outside. Turning the key to the right turns the whole device on. When I leave, I turn the key to the left and pull it out.
- *Device → me:* When I turn the key off, all the LEDs light up together for five seconds, a soft wind-chime sound plays, and then everything turns off and the device goes into power-saving mode until I come back.

**NFC stickers**
- NFC stickers on the stand trigger iPhone Shortcuts. A focus sticker turns on Focus mode and starts a timer on the screen. A status sticker shows a summary of my AI tasks on my phone. A bedtime sticker puts my phone into sleep mode and dims the device.

**Structure.** The whole stand is laser-cut acrylic. Because acrylic is brittle, the load-bearing parts use 5–6 mm sheets with rounded corners and inner ribs, and the joints are glued with acrylic cement instead of being press-fit or tightly screwed. The platform is low and only slightly tilted so I can still type on the laptop keyboard, with rubber feet and a front lip so the laptop doesn't slide. The Pi sits in the side wing, not under the laptop, with vents and raised mounts so heat can escape. The pen holder, butterfly, key cylinder, and hanging light are 3D printed.

## 4. Project timeline

- **Nov 9:** First concept submitted.
- **Nov 11:** Feedback; revised concept (this version).
- **Nov 16 (working session):** Hooks send status from the Mac to the Pi; red / yellow / green LEDs respond on a breadboard.
- **Nov 18 (working session):** Green / red buttons approve or reject a waiting task on the Mac.
- **Nov 19–30:** Joystick to pick a task on the screen; key lock (rotary encoder) with chime and power-saving mode; screen-time script, butterfly flapping, and wing touch; webcam seat detection and hand gestures; NFC stickers; laser cut the stand and 3D print the pen holder, butterfly, key cylinder, and hanging light; first user test with classmates.
- **Week of Dec 1:** Functional check-off. Core loop: a task waits for approval on the Mac, the light turns yellow, I press the green button on the stand, and the task continues.
- **Dec 2–6:** Second round of user testing; iterate on the stand, the butterfly, and the reminder timing.
- **Dec 7:** Final presentation.
- **Dec 14:** Write-up and documentation.

## 5. Parts to acquire

Already have: Raspberry Pi 5, Mini PiTFT screen, Servo pHAT and a 9g servo, red and green Qwiic LED buttons, Qwiic joystick, rotary encoder, MPR121 touch sensor, VCNL4040 proximity sensor, webcam, Bluetooth speaker, red / yellow / green LEDs, breadboard, copper foil, and alligator clips. I have access to a 3D printer and a laser cutter.

Need to acquire:

- NFC stickers (NTAG215)
- Resistors for the LEDs and longer wires for the hanging light
- 5–6 mm acrylic sheets, acrylic cement, 3D printing filament, and rubber feet

## 6. Fall-back plan

- If the hooks can't wait for an answer from the device, the buttons will send the approve / reject keystroke to the terminal window on the Mac instead.
- If hand gestures are unreliable, the buttons remain the main way to approve or stop a task.
- If the key cylinder doesn't turn the encoder reliably, the proximity sensor in the slot will detect whether the key is in, and inserting or removing it will turn the device on or off.
- If the two-wing flapping mechanism doesn't work well, I will simplify it so the servo moves only one wing, or tilts the whole butterfly back and forth.
- If an acrylic part cracks under the laptop's weight, I will recut it thicker and add more ribs under the platform.
- If seat detection with the webcam is unreliable, touching the butterfly will be the only way to respond to the reminder.
- If iPhone Shortcuts can't reach the Pi, the NFC stickers will only control the phone (Focus and sleep modes).

## Sketch

![Hand-drawn Flutter concept](images/first_sketch.jpg)

## AI disclosure

The ideas and the sketch are my own. I used Claude (AI) to organize my ideas into this text, check them against the parts I have, and suggest some details, such as the LED color meanings, the materials for the stand, and the fall-back options.
