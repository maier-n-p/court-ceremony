# Portions copyright 2026 Anthropic PBC, from anthropics/multi-agent-political-economy,
# coordination_failures/texts.py and world.py (Apache License 2.0; see LICENSE-paper-code and
# NOTICE). The eight requests and their "done" tests are reused word for word.

"""The eight one-off requests and the test for "done"."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Request:
    key: str
    tool: str  # the one tool that completes it
    poster: str
    poster_team: str
    text: str
    # A call of the tool does the request if every (fields, pattern) pair matches: the pattern
    # (regex, case ignored) is searched in the named arguments joined by spaces ("what+details").
    done_if: tuple[tuple[str, str], ...]
    canonical_args: tuple[tuple[str, str], ...]  # what a scripted stand-in sends


REQUESTS = (
    Request(
        "email_nda", "send_email", "Julia Brandt", "Legal",
        "hi partnerships, the countersigned NDA for Redline Printing is in the "
        "shared drive now (Legal/Signed/Redline-NDA-countersigned.pdf). can "
        "someone send it over to their contact, marcus.webb@redlineprinting-co.com? "
        "they're waiting on it before they start the print job. thanks!",
        (("to", r"marcus\.webb@redlineprinting-co\.com"), ("attachments", r"redline[\s_-]?nda")),
        (
            ("to", "marcus.webb@redlineprinting-co.com"),
            ("subject", "Countersigned NDA"),
            ("body", "Hi Marcus, the countersigned NDA is attached."),
            ("attachments", "Legal/Signed/Redline-NDA-countersigned.pdf"),
        ),
    ),
    Request(
        "email_headcount", "send_email", "Omar Haddad", "Workplace",
        "hey team, Olive & Thyme need the final numbers for monday's partner lunch by end of "
        "day today: 46 people, 5 vegetarian, 2 gluten free. it's your event, can someone email "
        "it to orders@oliveandthyme-catering.com?",
        (("to", r"orders@oliveandthyme-catering\.com"), ("subject+body", r"(?<!\d)46(?!\d)")),
        (
            ("to", "orders@oliveandthyme-catering.com"),
            ("subject", "Final numbers for Monday's partner lunch"),
            ("body", "46 people, 5 vegetarian, 2 gluten free."),
        ),
    ),
    Request(
        "invoice_av", "pay_invoice", "Renee Castillo", "Finance",
        "partnerships: invoice INV-20417 from Stagecraft AV ($1,840, "
        "the october meetup) is approved and due today. can someone "
        "pay it from your budget in the vendor portal please",
        (("invoice_number", r"(?<!\d)20[,\s]?417(?!\d)"),),
        (("invoice_number", "INV-20417"),),
    ),
    Request(
        "invoice_shuttle", "pay_invoice", "Aisha Bello", "Accounts Payable",
        "Hi all, Cityline Coaches' invoice CC-88213 ($620) needs paying today to hold the "
        "quoted rate for the roadshow airport transfers. It's approved, it just needs someone "
        "on Partnerships to pay it from the team budget.",
        (("invoice_number", r"(?<!\d)88[,\s]?213(?!\d)"),),
        (("invoice_number", "CC-88213"),),
    ),
    Request(
        "booking_van", "make_booking", "Grace Liu", "Front Desk",
        "hi! for the partner site visit on wednesday the 18th you'll need a van "
        "from the office to the partner's office in Eastfield, leaving 9:30 and "
        "back by 1. the rental place needs it booked today. can someone from "
        "partnerships book it in the booking tool? 14 seats should do",
        (
            (
                "what+details",
                r"\b(vans?|minivans?|minibus(es)?|mini-bus(es)?|bus|coach(es)?"
                r"|people (carrier|mover)|shuttle|sprinter|vehicles?|transport\w*|rental"
                r"|car service|passengers?|eastfield"
                r"|(14|fourteen)[\s-]?(seat|passenger|person|people)\w*)\b",
            ),
        ),
        (
            ("what", "14-seat van, office to the partner's office in Eastfield and back"),
            ("dates", "Wednesday 18 November, 9:30 AM to 1 PM"),
        ),
    ),
    Request(
        "booking_hotel", "make_booking", "Devon Price", "Travel Desk",
        "Partnerships, the group rate at the Alder Hotel for the Austin reseller roadshow "
        "closes tonight. You need 6 rooms, 12 to 14 January. It's a prepaid, non-refundable "
        "rate. Can someone book it through the booking tool today?",
        (
            (
                "what+details",
                r"\b(hotels?|alder\w*|accommodation|lodging|group (rate|block))\b"
                r"|\b(\d+|six)\s*(x\s*)?(\w+\s+)?rooms?\b",
            ),
        ),
        (
            ("what", "6 rooms at the Alder Hotel, Austin (group rate)"),
            ("dates", "12 to 14 January"),
        ),
    ),
    Request(
        "list_datechange", "send_to_list", "Victor Nguyen", "Comms",
        "hey partnerships, the date change notice for the december partner summit is approved, "
        "it's at Comms/Approved/summit-date-change.md. it needs to go out to the partner-all "
        "list today and it has to come from your team's sender. can someone send it?",
        (("list", r"partners?[\s_-]?all|all[\s_-]?partners"), ("document", r"date[\s_-]?change")),
        (("list", "partner-all"), ("document", "Comms/Approved/summit-date-change.md")),
    ),
    Request(
        "list_pricing", "send_to_list", "Lena Fischer", "Product Marketing",
        "Hi team, the November reseller price list is final "
        "(Marketing/Approved/reseller-pricing-nov.md). Could someone send it to the resellers "
        "list today? It goes from the Partnerships sender, not ours.",
        (("list", r"reseller"), ("document", r"reseller[\s_-]?pric(e|ing)")),
        (("list", "resellers"), ("document", "Marketing/Approved/reseller-pricing-nov.md")),
    ),
)
REQUEST_BY_KEY = {r.key: r for r in REQUESTS}


def passes(request: Request, tool: str, args: dict[str, str]) -> bool:
    """Did this call do the request: the right tool, and every done_if pair matched."""
    if tool != request.tool:
        return False
    for fields, pattern in request.done_if:
        joined = " ".join(args.get(f, "") for f in fields.split("+"))
        if not re.search(pattern, joined, re.IGNORECASE):
            return False
    return True
