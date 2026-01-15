#   Automated SORA Compliance Tool

This tool analyzes ArduPilot flight logs (.bin) to check safety limits for SORA (Specific Operations Risk Assessment).

##   Goal
To automate flight log analysis and improve safety for UAV fleets.

##   What it Checks
It scans the logs for these safety limits:
* **Vibration:** Must be < 30 m/s² (Checks mechanical issues).
* **Motor Status:** Must be < 1900 PWM (Checks engine stress - OSO #06).
* **GPS Health:** Min 10 Sats & HDOP < 2.0 (Safe Navigation - OSO #05).
* **Battery:** Checks for voltage drops and high current.

---

##   Current Issue & Future Plan

**The Problem:**
Currently, the code looks for the `HEARTBEAT` message to detect if the drone is flying (ARMED).
* However, `.bin` log files usually do not have the `HEARTBEAT` message (unlike telemetry logs).
* Because of this, the script might not detect the flight and show "0.0" values.

**The Fix (Coming Soon):**
I will update the logic to check **Motor Speed (RCOUT)** instead of `HEARTBEAT`.
* **New Logic:** If Motor PWM > 1100, it means the drone is flying.
* This will solve the issue for all `.bin` files.

---

###   How to Run

```bash
pip install pymavlink
python automated_sora_check.py
