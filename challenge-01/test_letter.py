import json
import unittest
from unittest.mock import Mock

import letter


class LetterTest(unittest.TestCase):
    def test_chained_activities(self):
        ctx = Mock()
        ctx.call_activity.side_effect = lambda fn, input: fn(None, json.loads(json.dumps(input)))
        flow = letter.letter_tube(ctx, letter.LETTER)
        request = next(flow)
        scored = flow.send(request)
        result = flow.send(scored)
        with self.assertRaises(StopIteration) as end:
            flow.send(result)
        self.assertEqual(end.exception.value, {
            "child": "Ada", "letterId": "L-0042", "wishes": ["BIK", "CHM", "PUP"],
            "niceScore": 92, "giftCode": "GIFT-BIK-0042",
        })
        self.assertEqual([c.args[0] for c in ctx.call_activity.call_args_list],
                         [letter.extract_wishes, letter.check_nice_list, letter.assign_gift])
        self.assertEqual([c.kwargs["input"] for c in ctx.call_activity.call_args_list],
                         [letter.LETTER, request, scored])

    def test_catalogue_order_and_duplicates(self):
        req = letter.extract_wishes(None, dict(letter.LETTER, text="puppy KITE kite bicycle"))
        self.assertEqual(req["wishes"], ["BIK", "KIT", "PUP"])

    def test_threshold_and_leading_zeroes(self):
        request = {"letterId": "L-0017", "child": "Bo", "wishes": ["KIT"]}
        scored = letter.check_nice_list(None, request)
        self.assertEqual(letter.assign_gift(None, scored)["giftCode"], "COAL-0017")
        self.assertEqual(letter.assign_gift(None, dict(scored, niceScore=70))["giftCode"],
                         "GIFT-KIT-0017")
