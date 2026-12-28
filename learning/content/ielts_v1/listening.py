from pathlib import Path


def q(kind, prompt, answer, why, options=()):
    return dict(kind=kind, prompt=prompt, accepted=answer.split("|"), why=why, options=options)


def mc(prompt, answer, why, *options):
    return q("Multiple choice", prompt, answer, why, options)


def form(prompt, answer, why):
    return q("Form completion", prompt, answer, why)


def note(prompt, answer, why):
    return q("Note completion", prompt, answer, why)


def sentence(prompt, answer, why):
    return q("Sentence completion", prompt, answer, why)


def location(place, answer, why):
    return q("Map labeling", place, answer, why, list("ABCDEF"))


def match(prompt, speaker, why):
    return q("Matching", prompt, speaker, why, ["Anna", "Jess", "Tutor"])


LISTENING = [
    dict(title="Conversation · A change of venue", track="festival", questions=[
        form("Event day: ___", "Saturday", "Maya opens with Saturday’s forecast."),
        mc("What rules out the outdoor stage?", "Wind", "Rain may stop; the supplier objects to stronger wind.", "Rain", "Wind", "Heat"),
        form("Sports centre: hall available after ___ pm", "two|2|2:00", "The morning is occupied by a match."),
        form("Morning sport: ___", "basketball", "The basketball booking prevents an early start."),
        form("Workshop venue proposed: ___", "library|the library", "Dan suggests its meeting room."),
        form("Children booked: ___", "28|twenty eight|twenty-eight", "Thirty includes two tutors."),
        note("Transport: ask about hiring a ___", "van", "Dan’s neighbour runs a taxi company."),
        note("Concert: maximum audience per show ___", "160|one hundred and sixty|a hundred and sixty", "The fire limit applies even if people stand."),
        mc("How does Dan propose accommodating everyone?", "Repeat the show", "He suggests the band play twice.", "Hire extra chairs", "Repeat the show", "Allow standing"),
        sentence("Dan will send details by ___.", "noon", "His final promise sets the deadline."),
    ]),
    dict(title="Monologue · Willow Field tour", track="tour",
         script=Path(__file__).with_name("tour.txt").read_text(encoding="utf8"), questions=[
        mc("What requires permission?", "Photographing volunteers", "Plants may be photographed freely.", "Exploring later", "Photographing plants", "Photographing volunteers"),
        note("Guided tour ends: ___", "noon|12|12:00", "Four is closing time for the gates."),
        location("Tool shed", "E", "Immediately west of the south gate path."),
        location("Shop", "F", "Opposite the shed on the east side."),
        location("Orchard", "C", "Follow the west branch at the crossroads."),
        location("Glasshouse", "D", "The east branch reaches the former café site."),
        location("Café", "A", "It moved to the north-west corner."),
        sentence("To register, write your name on the ___ beside the pond.", "board", "The shop no longer handles bookings."),
        note("Basket workshop fee: £___", "6|six", "The herb session alone is free."),
        sentence("Participants should bring their own ___.", "gloves", "Tools are provided but gloves are requested."),
    ]),
    dict(title="Academic discussion · Seminar marks", track="seminar", questions=[
        mc("What change is under discussion?", "Assessing participation", "The department wants contributions to count.", "Assessing participation", "Shortening seminars", "Replacing tutors"),
        match("Who initially suggests counting turns?", "Anna", "Anna considers frequency transparent."),
        sentence("Students might earn marks by learning to ___.", "interrupt", "Anna fears rewarding interruptions."),
        match("Who first proposes a written reflection?", "Jess", "Jess wants students to explain a change in thinking."),
        match("Who questions whether reflections reveal benefits to peers?", "Tutor", "The tutor distinguishes learning from contributing."),
        match("Who cites useful comments made the next day?", "Anna", "Anna defends slower thinkers."),
        note("Suggested submission window: ___ days", "two|2", "After two days attention shifts to the next topic."),
        mc("What would the revised reflection explain?", "Impact on a peer", "Jess asks what a contribution enabled someone else to do.", "Attendance", "Impact on a peer", "Time spent preparing"),
        note("Unmarked pilot: ___ seminars", "3|three", "The tutor proposes three trials."),
        sentence("The same examples will be assessed by two ___.", "tutors", "Comparisons will test consistency of interpretation."),
    ]),
    dict(title="Lecture · Counting urban birds", track="ecology", questions=[
        note("Survey species: ___", "blackbirds|blackbird", "The example concerns blackbirds."),
        note("Earlier survey month: ___", "February", "April is compared with February."),
        mc("What exactly doubled?", "Reported encounters", "A count alone cannot establish population size.", "Habitat area", "Reported encounters", "Bird population"),
        sentence("In spring the male can be heard singing from a ___.", "rooftop", "This exposed position makes detection easier."),
        sentence("In winter it may feed beneath a ___.", "hedge", "The bird is both quiet and concealed."),
        mc("What can vary even with identical observation times and locations?", "Totals recorded", "The observer may detect different numbers.", "Visit duration", "Site boundaries", "Totals recorded"),
        note("Method: revisit within a short ___", "period", "A short gap reduces the chance of real movement."),
        note("Visit on which the bird goes unheard: the ___ visit", "second|2nd", "It is heard on visits one and three."),
        sentence("The calculation assumes stable ___.", "occupancy", "Otherwise the bird may genuinely be absent."),
        mc("Why are long intervals a problem?", "Birds may relocate", "Movement confounds estimates of detection error.", "Birds may relocate", "Observers must change", "Equipment wears out"),
    ]),
]
