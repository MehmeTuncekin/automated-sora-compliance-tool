from pymavlink import mavutil
import glob
import os
# --- SAFETY THRESHOLDS (Aligned with SORA OSO Requirements) ---
# Vibration Limit: >30 m/s^2 indicates mechanical loose (risk of IMU clipping)
VIBE_LIMIT = 30.0
# Motor Saturation: >1900 PWM indicates propulsion system is near capacity (OSO #06 - C3 Link & Performance)
MOTOR_LIMIT = 1900
# GPS Integrity: Minimum 10 satellites required for safe BVLOS navigation (OSO #05)
MIN_SAT_LIMIT = 10
# HDOP Limit: Dilution of precision check for geofence compliance
MAX_HDOP_LIMIT = 2.0
# Battery Safety: Threshold to prevent mid-air power loss
MIN_VOLT_LIMIT = 21.0
MAX_AMP_LIMIT = 45.0
FILE_PATH  = "*.bin"

def scan_logs():
  log_list = glob.glob(FILE_PATH)

  if not log_list:
    print(f"ERROR: No .bin files were found in this folder!")
    return

  print(f"{len(log_list)} log files found. Scanning.. \n")
  print("-" * 85)
  print(f"{'FILE NAME':<30} | {'STATUS':<10} | {'DETAIL'}")
  print("-" * 85)

  faulty_files = []


  for file in log_list:
    status, message = analyze_flight_log(file)

    if status == 'PASS':
        print(f"{file:<30} | ✅ {status:<10} | {message}")
    else:
        print(f"{file:<30} | ❌ {status:<10} | {message}")
        faulty_files.append(file)
  print("\n" + "="*85)
  print("FLEET SORA COMPLIANCE AUDIT")
  print("="*85)
  print(f"Total Scanned: {len(log_list)}")
  print(f"SORA Compliant:    {len(log_list) - len(faulty_files)}")
  print(f"Non-Compliant:   {len(faulty_files)}")

  if faulty_files:
    print("\n NON-COMPLIANT FLIGHTS (SORA VIOLATIONS):")

    for fault in faulty_files:
      print(f"{fault}")
  else:
    print("\n All flights are SORA compliant. Ready for next operation.")

def analyze_flight_log(file_path):
      # Initialize MAVLink connection
  try:
    mlog = mavutil.mavlink_connection(file_path)
  except:
    return "FAULT", "Cannot open file"

  max_vibe = 0
  motor_fault = 0
  min_satellite = 100
  max_hdop_pdop = 0
  min_voltage = 100
  max_amper = 0
  is_armed = False
  vibe_error_counter = 0
  fault = False

      # --- MAIN LOOP: ITERATE THROUGH LOG MESSAGES ---
  while True:
      msg = mlog.recv_match(type=['HEARTBEAT','VIBE','RCOUT','GPS','BAT'], blocking = True)
      if not msg: 
          break
      # Check System Status
      if msg.get_type() == 'HEARTBEAT':
          if msg.base_mode & 128:
              is_armed = True
          else:
              is_armed = False
      if is_armed == True:

      # 1. VIBRATION CHECK
          if msg.get_type() == 'VIBE':
            current_vibe = max(msg.Vibe_X, msg.Vibe_Y, msg.Vibe_Z)
            if current_vibe > max_vibe:
              max_vibe = current_vibe

            if current_vibe > VIBE_LIMIT:
              vibe_error_counter += 1
              if vibe_error_counter > 25:
                fault = True
            else:
              vibe_error_counter = 0

      # 2. MOTOR SATURATION
          if msg.get_type() == 'RCOUT':
            motor_current_pwm = [msg.C1, msg.C2, msg.C3, msg.C4]
            if any(m > MOTOR_LIMIT for m in motor_current_pwm):
              motor_fault += 1

      # 3. NAVIGATION SAFETY
      if is_armed and msg.get_type() == 'GPS':
        if msg.NSats > 0:
            current_min_satellite = msg.NSats
            if current_min_satellite < min_satellite:
              min_satellite = current_min_satellite

        current_max_hdop = msg.HDop
        if current_max_hdop > max_hdop_pdop:
          max_hdop_pdop = current_max_hdop

      # 4. POWER SYSTEM (Battery Health)
      if is_armed and msg.get_type() == 'BAT':
        current_volt = msg.Volt / 100.0
        current_amp = msg.Curr / 100.0

        if current_volt > 0:
          if current_volt < min_voltage:
            min_voltage = current_volt

        if current_amp > max_amper:
          max_amper = current_amp

      # --- ERROR AGGREGATION & REPORTING ---
  detected_faults = []


  if fault == True:
    detected_faults.append(f"High Vibe({max_vibe:.1f})")
  if motor_fault > 50:
    detected_faults.append(f"High Motor PWM({motor_fault})")
  if min_satellite < MIN_SAT_LIMIT:
    detected_faults.append(f"Low Sat({min_satellite})")
  if max_hdop_pdop > MAX_HDOP_LIMIT:
    detected_faults.append(f"Bad HDOP({max_hdop_pdop:.2f})")
  if min_voltage < MIN_VOLT_LIMIT:
    detected_faults.append(f"Low Batt({min_voltage:.1f}V)")
  if max_amper > MAX_AMP_LIMIT:
    detected_faults.append(f"High Amp({max_amper:.1f}A)")
  if len(detected_faults) > 0:
    collected_message = ", ".join(detected_faults)
    return "FAIL",collected_message
  else:
    return "PASS", f"MaxVibe:{max_vibe:.1f} | MaxAmp:{max_amper:.1f} | Sat:{min_satellite}"

if __name__ == "__main__":
    scan_logs()
