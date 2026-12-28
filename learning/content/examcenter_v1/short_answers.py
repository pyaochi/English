"""Curated short-answer items (A1-C2).

Each item accepts one or more short typed answers. The grader normalises case,
spacing and punctuation, and accepts any listed answer form.
"""

SHORT_ANSWERS = [
    {"level": "A1", "skill": "reading",
     "passage": "Tom has two cats and one dog. The dog is big and brown.",
     "prompt": "How many cats does Tom have?",
     "answers": ["two", "2", "two cats", "2 cats"],
     "why": "The passage says Tom has two cats. Both the digit and the word are accepted."},
    {"level": "A1", "skill": "grammar",
     "prompt": "Write the past tense of the verb \u201cgo\u201d.",
     "answers": ["went"],
     "why": "Go is an irregular verb: go \u2192 went."},
    {"level": "A2", "skill": "reading",
     "passage": "Emma gets up at six o'clock. She runs for thirty minutes before breakfast.",
     "prompt": "How long does Emma run before breakfast?",
     "answers": ["thirty minutes", "30 minutes", "half an hour", "30 mins", "thirty mins"],
     "why": "The passage says she runs for thirty minutes before breakfast."},
    {"level": "A2", "skill": "vocabulary",
     "prompt": "Write the noun form of the verb \u201cdecide\u201d.",
     "answers": ["decision"],
     "why": "The verb decide forms the noun decision: \u201cIt was a difficult decision.\u201d"},
    {"level": "B1", "skill": "reading",
     "passage": "Although the museum is free on Sundays, it is often crowded, so locals prefer to visit on "
                "weekday mornings.",
     "prompt": "On which day is the museum free?",
     "answers": ["Sunday", "Sundays", "on Sunday", "on Sundays"],
     "why": "The passage states that the museum is free on Sundays."},
    {"level": "B1", "skill": "grammar",
     "prompt": "Complete the sentence with one word: She has lived in this city ___ 2019.",
     "answers": ["since"],
     "why": "Use since with a starting point in time and the present perfect: \u201cShe has lived here since 2019.\u201d"},
    {"level": "B2", "skill": "reading",
     "passage": "The council rejected the proposal not because it was expensive, but because residents feared "
                "it would change the character of the old harbour.",
     "prompt": "What did residents fear the proposal would change?",
     "answers": ["the character of the old harbour", "the character of the harbour",
                 "the character of the old harbor", "the character of the harbor",
                 "the old harbour's character", "the old harbor's character"],
     "why": "The passage gives the residents' reason: they feared it would change the character of the old harbour. "
            "The rejection was not mainly about cost."},
    {"level": "B2", "skill": "vocabulary",
     "prompt": "Which word means \u201ca feeling of respect mixed with wonder\u201d? Type the word.",
     "answers": ["awe"],
     "why": "Awe is the feeling of respect, wonder and sometimes slight fear inspired by something impressive."},
    {"level": "C1", "skill": "reading",
     "passage": "Her argument was compelling, yet it rested on a fragile premise: that public trust, once lost, "
                "can be rebuilt simply by publishing more data.",
     "prompt": "Which assumption does the writer say her argument depends on?",
     "answers": ["that public trust once lost can be rebuilt simply by publishing more data",
                 "that publishing more data can rebuild lost public trust",
                 "public trust can be rebuilt simply by publishing more data",
                 "publishing more data can rebuild lost public trust",
                 "that public trust can be rebuilt by publishing more data"],
     "why": "The writer calls this premise fragile: the argument assumes that more data alone restores lost public trust."},
    {"level": "C1", "skill": "vocabulary",
     "prompt": "Complete the sentence with one word: The minister's evasive answers only ___ suspicions that she "
               "had something to hide.",
     "answers": ["fuelled", "fueled", "fed", "heightened", "deepened", "reinforced"],
     "why": "The verb must express increasing or strengthening suspicion. Fuelled (US: fueled), fed, heightened, "
            "deepened and reinforced all fit naturally."},
    {"level": "C2", "skill": "reading",
     "passage": "Far from resolving the dispute, the tribunal's ruling merely shifted it to a different forum, "
                "leaving the underlying question of ownership as unsettled as before.",
     "prompt": "According to the writer, what question did the ruling leave unsettled?",
     "answers": ["the underlying question of ownership", "the question of ownership", "the ownership question",
                 "ownership", "who owned the property", "who owns the property"],
     "why": "The ruling moved the dispute to another forum but left the underlying question of ownership unresolved."},
    {"level": "C2", "skill": "vocabulary",
     "prompt": "Write an adjective meaning \u201cgiven to sudden and unaccountable changes of mood or behaviour\u201d.",
     "answers": ["capricious", "mercurial", "erratic", "unpredictable"],
     "why": "Capricious describes someone who changes mood or behaviour suddenly and without apparent reason. "
            "Mercurial, erratic and unpredictable are close synonyms."},
]
