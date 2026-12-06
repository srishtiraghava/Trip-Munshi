"""Verify Twilio credentials + sandbox without sending anything, or send ONE test message with --send.

    python -m scripts.twilio_check            # auth + sandbox number sanity
    python -m scripts.twilio_check --send     # sends "Trip Munshi test" to MUNSHI_DEMO_PHONE
"""
import sys

from munshi.core import config


def main():
    from twilio.rest import Client
    c = Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN)
    acct = c.api.accounts(config.TWILIO_ACCOUNT_SID).fetch()
    print("account:", acct.friendly_name, acct.status)
    print("from   :", config.TWILIO_WHATSAPP_FROM)
    print("demo to:", config.DEMO_PHONE or "(unset - set MUNSHI_DEMO_PHONE)")
    print("join   :", config.TWILIO_SANDBOX_JOIN_CODE or "(unset - set TWILIO_SANDBOX_JOIN_CODE)")
    if "--send" in sys.argv:
        if not config.DEMO_PHONE:
            sys.exit("set MUNSHI_DEMO_PHONE first")
        m = c.messages.create(from_=config.TWILIO_WHATSAPP_FROM, to=f"whatsapp:{config.DEMO_PHONE}",
                              body="Trip Munshi test: sandbox OK")
        print("sent:", m.sid, m.status)


if __name__ == "__main__":
    main()
