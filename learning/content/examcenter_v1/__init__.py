"""Curated examination-center content (version 1).

Existing verified banks (grammar, vocabulary, reading, listening and writing
tasks) are imported separately by ``learning.exam_seed``. Everything collected
here was written for the examination center.
"""
from . import (arrange_a, arrange_b, corrections_a, corrections_b, listening_extra, matching,
               short_answers, speaking_a, speaking_b)

SPEAKING = speaking_a.SPEAKING + speaking_b.SPEAKING
CORRECTIONS = corrections_a.CORRECTIONS + corrections_b.CORRECTIONS
ARRANGEMENTS = arrange_a.ARRANGEMENTS + arrange_b.ARRANGEMENTS
LISTENING_EXTRA = listening_extra.LISTENING
MATCHING = matching.MATCHING
SHORT_ANSWERS = short_answers.SHORT_ANSWERS

__all__ = ["SPEAKING", "CORRECTIONS", "ARRANGEMENTS", "LISTENING_EXTRA", "MATCHING", "SHORT_ANSWERS"]
