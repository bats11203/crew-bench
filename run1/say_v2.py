"""Ledger's say_turn, with four small fixes by Gunnery: capitals and unknown sides, broken numbers, land not checked, port heard twice."""
import math
PHRASE={"port":"hard port","starboard":"hard starboard","port_reverse":"reverse, port","starboard_reverse":"reverse, starboard","hold_reverse":"full reverse"}
def say_turn(hits_hold,hits_best,frames,land_seconds,action,side=None,water_clear=False):
    s=str(side).strip().lower() if side else ""
    danger=f"Torpedoes, {s}" if s in("port","starboard","ahead","astern") else "Torpedoes"
    try: ok=float(hits_hold)-float(hits_best)>=.5 and int(frames)>=2
    except (TypeError,ValueError,OverflowError): return danger
    if not ok or water_clear is not True or action not in PHRASE: return danger
    if land_seconds is not None and not float(land_seconds)>15: return danger
    return f"{danger}. {PHRASE[action].capitalize()}"
