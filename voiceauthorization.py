#!/usr/bin/env python3
"""
Payroc Voice Authorization IVR Automation Tool
Target: 1-800-991-9911
For authorized pentesting only.
"""

import time
import sys
import threading
import argparse
from typing import Optional, List

# ============================================================
# Configuration
# ============================================================

SIP_USER = "your_sip_username"
SIP_PASS = "your_sip_password"
SIP_DOMAIN = "your.sip.provider.com"

TARGETS = {
    "payroc": {
        "number": "18009919911",
        "name": "Payroc Voice Auth (MIDs starting with 52 or 1-9)",
        "description": "Generic VISA/MC voice authorization",
        "processor": "Payroc/FIS"
    },
    "worldpay": {
        "number": "18006459120",
        "name": "Worldpay Voice Auth (MIDs 434, 5166, 708)",
        "description": "Worldpay voice authorization for specific MID prefixes",
        "processor": "Worldpay"
    },
    "fiserv": {
        "number": "18002281122",
        "name": "Fiserv/Omaha Voice Auth (MIDs 434, 5166)",
        "description": "Visa/MC voice authorization - full card entry",
        "processor": "Fiserv/First Data"
    },
    "tsys": {
        "number": "18002914840",
        "name": "TSYS Voice Auth",
        "description": "TSYS voice authorization - last 12 digits of MID",
        "processor": "TSYS"
    }
}

# ============================================================
# SIP Call Abstraction
# ============================================================

class SIPCall:
    """SIP call handler - replace with pjsua2, Twilio, or Asterisk in production"""
    
    def __init__(self):
        self.call_active = False

    def dial(self, number: str) -> bool:
        print(f"\n[SIP] Dialing 1-{number[:3]}-{number[3:6]}-{number[6:]}...")
        time.sleep(1.5)
        self.call_active = True
        print("[SIP] Call connected.")
        return True

    def send_dtmf(self, digits: str):
        """Send DTMF tones"""
        if not digits:
            return
        print(f"[DTMF] >>> {digits}")
        time.sleep(0.1 * len(digits) + 0.3)  # simulate transmission time

    def wait_for_prompt(self, seconds: float = 2.0):
        """Wait for IVR to speak its prompt"""
        time.sleep(seconds)

    def capture_audio(self, duration_s: float = 2.0) -> Optional[str]:
        """Capture and transcribe audio - stub for now"""
        time.sleep(duration_s)
        return None

    def hangup(self):
        print("[SIP] Hanging up.\n")
        self.call_active = False


# ============================================================
# Payroc IVR Flow Engine
# ============================================================

class PayrocIVR:
    """
    Payroc 1-800-991-9911 IVR interaction engine.
    
    Known menu:
      1. Call connects
      2. Press 1 for service
      3. Enter Merchant ID + #
      4. Enter billing ZIP code + #
      5. Press 1 to authorize sale
    """
    
    def __init__(self, call: SIPCall):
        self.call = call

    def dial(self):
        """Initiate the call"""
        return self.call.dial("18009919911")

    def press_one_for_service(self):
        """Press 1 to start"""
        print("[*] Step 1: Pressing 1 for service...")
        self.call.wait_for_prompt(3.0)  # Wait for initial greeting
        self.call.send_dtmf("1")
        self.call.wait_for_prompt(1.5)

    def enter_merchant_id(self, merchant_id: str):
        """Enter merchant ID followed by #"""
        print(f"[*] Step 2: Entering Merchant ID: {merchant_id}")
        self.call.wait_for_prompt(2.0)  # Wait for prompt
        self.call.send_dtmf(f"{merchant_id}#")
        self.call.wait_for_prompt(1.5)

    def enter_zip(self, zip_code: str):
        """Enter billing ZIP code followed by #"""
        print(f"[*] Step 3: Entering ZIP code: {zip_code}")
        self.call.wait_for_prompt(2.0)
        self.call.send_dtmf(f"{zip_code}#")
        self.call.wait_for_prompt(1.5)

    def authorize_sale(self):
        """Press 1 to authorize the sale"""
        print("[*] Step 4: Pressing 1 to authorize...")
        self.call.wait_for_prompt(2.0)
        self.call.send_dtmf("1")
        self.call.wait_for_prompt(3.0)

    def full_auto_auth(self, merchant_id: str, zip_code: str):
        """Run the complete authorization flow automatically"""
        print(f"\n{'='*55}")
        print(f"  PAYROC VOICE AUTHORIZATION")
        print(f"  MID: {merchant_id}   ZIP: {zip_code}")
        print(f"{'='*55}\n")

        self.dial()
        self.press_one_for_service()
        self.enter_merchant_id(merchant_id)
        self.enter_zip(zip_code)
        self.authorize_sale()

        # Capture any final response
        response = self.call.capture_audio(2.0)
        self.call.hangup()

        if response:
            print(f"[IVR RESPONSE] {response}")

        print("[✓] Voice authorization flow complete.")
        return True

    def interactive_mode(self):
        """Step through each prompt manually with user input"""
        print(f"\n{'='*55}")
        print(f"  PAYROC INTERACTIVE MODE")
        print(f"  You'll be asked what to send at each step.")
        print(f"{'='*55}\n")

        self.dial()
        
        steps = [
            ("Press 1 for service", "1"),
            ("Enter Merchant ID + #", None),  # user input
            ("Enter billing ZIP + #", None),  # user input
            ("Press 1 to authorize", "1"),
        ]

        for prompt_text, default_dtmf in steps:
            print(f"\n[IVR EXPECTS] {prompt_text}")
            self.call.wait_for_prompt(2.0)
            
            if default_dtmf:
                print(f"[AUTO] Sending: {default_dtmf}")
                self.call.send_dtmf(default_dtmf)
                self.call.wait_for_prompt(1.5)
            else:
                user_input = input("[HUMAN] Enter DTMF to send: ").strip()
                if user_input.lower() in ('q', 'quit', 'exit', 'done'):
                    break
                self.call.send_dtmf(user_input)
                self.call.wait_for_prompt(1.5)

        self.call.wait_for_prompt(2.0)
        self.call.hangup()
        print("\n[✓] Interactive flow complete.")


# ============================================================
# Payroc Menu Mapper (with live audio capture)
# ============================================================

class PayrocMenuMapper:
    """
    Calls the Payroc IVR repeatedly with different inputs
    to map the menu structure and detect response patterns.
    """
    
    def __init__(self, call: SIPCall):
        self.call = call

    def test_input(self, test_label: str, dtmf_sequence: str, 
                   wait_before: float = 3.0, wait_after: float = 4.0):
        """Single test: dial, send DTMF, observe response"""
        print(f"\n{'─'*50}")
        print(f"  TEST: {test_label}")
        print(f"  DTMF: '{dtmf_sequence}'")
        print(f"{'─'*50}")
        
        self.call.dial("18009919911")
        self.call.wait_for_prompt(wait_before)
        self.call.send_dtmf(dtmf_sequence)
        
        # Listen for response
        print("[*] Listening for IVR response...")
        audio = self.call.capture_audio(wait_after)
        if audio:
            print(f"[✓] CAPTURED: {audio}")
        else:
            print("[ ] No audio captured (silence or inaudible)")
        
        self.call.hangup()
        time.sleep(1)  # Politeness delay between calls

    def run_all_tests(self):
        """Run a battery of tests against the Payroc IVR"""
        
        print(f"\n{'='*55}")
        print(f"  PAYROC IVR MENU MAPPER")
        print(f"  Target: 1-800-991-9911")
        print(f"  Runs {len(self._get_tests())} test cases")
        print(f"{'='*55}\n")
        
        for test in self._get_tests():
            self.test_input(*test)
        
        print(f"\n{'='*55}")
        print(f"  MENU MAPPING COMPLETE")
        print(f"{'='*55}")

    @staticmethod
    def _get_tests():
        return [
            # ----- Main menu exploration -----
            ("Press '0' (operator?)", "0", 3.0, 4.0),
            ("Press '#' (skip?)", "#", 3.0, 4.0),
            ("Press '*' (back?)", "*", 3.0, 4.0),
            ("Press '1' (expected main option)", "1", 3.0, 4.0),
            ("Press '2' (alternate option)", "2", 3.0, 4.0),
            ("Press '3' (alternate option)", "3", 3.0, 4.0),
            ("Press '9' (alternate option)", "9", 3.0, 4.0),

            # ----- Wrong merchant ID tests -----
            ("MID: 000000000000 (all zeros)", "1,000000000000#", 3.0, 4.0),
            ("MID: 123456 (short - 6 digits)", "1,123456#", 3.0, 4.0),
            ("MID: 123456789 (medium - 9 digits)", "1,123456789#", 3.0, 4.0),
            ("MID: 999999999999 (12 nines)", "1,999999999999#", 3.0, 4.0),
            ("MID: 1111111111111111 (16 digits - card length)", "1,1111111111111111#", 3.0, 4.0),

            # ----- Invalid ZIP tests (after valid-looking MID) -----
            ("MID: 520000000001 + ZIP: 00000", "1,520000000001#,00000#", 5.0, 4.0),
            ("MID: 520000000001 + ZIP: 99999", "1,520000000001#,99999#", 5.0, 4.0),
            ("MID: 520000000001 + ZIP: ABCDE (non-numeric)", "1,520000000001#,ABCDE#", 5.0, 4.0),
            ("MID: 520000000001 + ZIP: 123 (short)", "1,520000000001#,123#", 5.0, 4.0),

            # ----- Boundary / overflow tests -----
            ("MID: 50 '1's (buffer overflow attempt)", f"1,{'1'*50}#", 3.0, 5.0),
            ("MID: 100 '2's (buffer overflow attempt)", f"1,{'2'*100}#", 3.0, 5.0),
            ("MID: 200 '3's (buffer overflow attempt)", f"1,{'3'*200}#", 3.0, 5.0),
            ("MID: with special characters", "1,12345*67890#", 3.0, 4.0),
            ("MID+Pause: rapid # entry", "1,##", 3.0, 4.0),

            # ----- Timing tests -----
            ("Rapid DTMF (no wait between digits)", "1" + "123456789012#", 0.5, 4.0),
            ("Very slow entry (waiting between digits)", "1,1...2...3...4...5...6...#", 1.0, 5.0),

            # ----- Auth tests (after reaching that stage) -----
            ("Full flow: MID=520000000001 ZIP=90210 then press 0 instead of 1",
             "1,520000000001#,90210#,0", 5.0, 4.0),
            ("Full flow: MID=520000000001 ZIP=90210 then press 2 instead of 1",
             "1,520000000001#,90210#,2", 5.0, 4.0),
            ("Full flow: MID=520000000001 ZIP=90210 then press * instead of 1",
             "1,520000000001#,90210#,1", 5.0, 5.0),
        ]


# ============================================================
# Live Bridge Mode
# ============================================================

class PayrocLiveBridge:
    """
    Two-way bridge: you hear the IVR prompts and type DTMF responses
    in real-time at your own pace.
    """
    
    def __init__(self, call: SIPCall):
        self.call = call
        self.running = False

    def start(self):
        print(f"\n{'='*55}")
        print(f"  PAYROC LIVE BRIDGE MODE")
        print(f"  Type DTMF digits and press Enter to send them")
        print(f"  Commands: 'quit'=hangup | 'help'=commands")
        print(f"{'='*55}\n")
        
        self.call.dial("18009919911")
        self.running = True
        
        # Start audio listener thread
        listener = threading.Thread(target=self._audio_loop, daemon=True)
        listener.start()
        
        # Main input loop
        try:
            while self.running:
                cmd = input().strip()
                if cmd.lower() == 'quit':
                    self.running = False
                elif cmd.lower() == 'help':
                    print("Commands:")
                    print("  <digits>    Send DTMF tones (e.g. 1 or 12345#)")
                    print("  wait <sec>  Wait N seconds (e.g. wait 3)")
                    print("  quit        Hang up and exit")
                    print("  help        This menu")
                elif cmd.lower().startswith('wait '):
                    try:
                        secs = float(cmd.split()[1])
                        print(f"[*] Waiting {secs}s...")
                        time.sleep(secs)
                    except: pass
                elif cmd:
                    self.call.send_dtmf(cmd)
        except KeyboardInterrupt:
            self.running = False
        
        self.call.hangup()
        print("\n[✓] Bridge mode ended.")

    def _audio_loop(self):
        """Background thread: periodically capture and print audio"""
        while self.running:
            audio = self.call.capture_audio(2.0)
            if audio:
                print(f"[IVR] {audio}")


# ============================================================
# CLI Entry Point
# ============================================================

def print_banner():
    print(r"""
   ____                      _              
  |  _ \ __ _ _ __ ___  _ __(_)_   _____ ___ 
  | |_) / _` | '__/ _ \| '__| \ \ / / __/ _ \
  |  __/ (_| | | | (_) | |  | |\ V / (_| (_) |
  |_|   \__,_|_|  \___/|_|  |_| \_/ \___\___/
                                               
   Payroc Voice Authorization IVR Tool
   Target: 1-800-991-9911
   Authorized pentesting only.
    """)

def main():
    print_banner()
    
    parser = argparse.ArgumentParser(
        description="Payroc Voice Authorization IVR Pentesting Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    
    parser.add_argument("--target", choices=list(TARGETS.keys()), default="payroc",
                       help="Voice auth number to target (default: payroc)")
    parser.add_argument("--mode", choices=["auto", "interactive", "map", "bridge"],
                       default="auto", help="Operation mode")
    parser.add_argument("--merchant", "-m", help="Merchant ID")
    parser.add_argument("--zip", "-z", help="Billing ZIP code")
    parser.add_argument("--output", "-o", help="Save results to file")

    args = parser.parse_args()
    target_info = TARGETS[args.target]
    
    print(f"Target: {target_info['name']}")
    print(f"Number: 1-{target_info['number'][:3]}-{target_info['number'][3:6]}-{target_info['number'][6:]}")
    print(f"Processor: {target_info['processor']}\n")

    call = SIPCall()

    if args.mode == "map":
        mapper = PayrocMenuMapper(call)
        mapper.run_all_tests()
        return

    if args.mode == "bridge":
        bridge = PayrocLiveBridge(call)
        bridge.start()
        return

    # Auto or interactive mode
    ivr = PayrocIVR(call)

    if args.mode == "auto":
        mid = args.merchant or input("Enter Merchant ID: ").strip()
        zipc = args.zip or input("Enter ZIP code: ").strip()
        ivr.full_auto_auth(mid, zipc)
    else:
        ivr.interactive_mode()


if __name__ == "__main__":
    main()
