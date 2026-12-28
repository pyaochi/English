from .listening import q, mc, sentence


def fact(prompt, answer, why):
    return q("True / False / Not Given", prompt, answer, why, ["True", "False", "Not Given"])


def view(prompt, answer, why):
    return q("Yes / No / Not Given", prompt, answer, why, ["Yes", "No", "Not Given"])


def info(prompt, answer, why):
    return q("Matching information", "Which paragraph mentions " + prompt + "?", answer, why, list("ABCD"))


def heading(letter, answer, options, why):
    return q("Matching headings", "Best heading for paragraph " + letter, answer, why, options)


def summary(prompt, answer, why):
    return q("Summary completion", prompt, answer, why)


def short(prompt, answer, why):
    return q("Short answer", prompt, answer, why)


shade = ["A misleading average", "A natural comparison", "The cost of planting", "A change of destination"]
sound = ["A vanished trade", "Comparing materials", "An accidental discovery", "A warning about scale"]
tools = ["Making a reservation", "Extending a loan", "Joining the scheme", "Disposing of tools"]
repair = ["A profitable failure", "A new kind of lesson", "Measuring lasting success", "A national campaign"]

ACADEMIC = [
    dict(title="Where shade counts", passage="""A  The city of Marden reports that trees now cover a quarter of its area. For a commuter waiting in the sun, however, this impressive statistic offers little comfort. A single wooded hillside accounts for nearly half the canopy. The team studying heat exposure therefore swapped aerial photographs for a map of pedestrian journeys.

B  A delayed paving contract offered an unexpected opportunity. Two parallel streets had identical shelters, similar traffic and the same orientation. Mature trees shaded the western street, while planting on the other had been postponed. On six clear afternoons researchers placed sensors at shoulder height at both stops. The air temperatures differed by less than one degree, yet the instruments measuring radiant heat showed a much larger gap.

C  Interviews revealed a second effect. Several residents walked past the nearer stop to wait under the trees. In doing so they spent an extra four minutes outdoors. Whether this detour reduced their total exposure depended partly on the interval between buses. Nobody had recorded actual arrival times.

D  I believe the next survey should follow passengers from door to door. A cooler place to stand is valuable, but judging the entire journey from a stationary instrument risks counting a benefit twice. Transport planners could help by sharing vehicle logs before the summer begins.""", questions=[
        heading("A", shade[0], shade, "The citywide proportion hides uneven distribution."),
        heading("B", shade[1], shade, "A delay creates two comparable sites."),
        heading("C", shade[3], shade, "People chose a more distant stop."),
        fact("Trees cover half of Marden.", "False", "A says a quarter; half refers to the hillside’s share."),
        fact("Both streets faced the same direction.", "True", "B specifies identical orientation."),
        fact("The sensors were imported.", "Not Given", "B describes placement but gives no origin."),
        short("What replaced aerial photographs? Give the object, in two words.", "a map", "A describes a map of pedestrian journeys."),
        sentence("The team took measurements at ___ height.", "shoulder", "B locates the sensors."),
        mc("Which measurement showed the greater contrast?", "Radiant heat", "Air differed by less than a degree.", "Traffic", "Air temperature", "Radiant heat"),
        summary("The detour added ___ minutes outdoors.", "four|4", "C gives the additional walking time."),
        summary("The benefit depended on the ___ between buses.", "interval", "C connects waiting time to exposure."),
        info("a proposed source of transport data", "D", "Vehicle logs could supply missing information."),
        view("The author thinks fixed sensors alone can establish the benefit for a whole journey.", "No", "D explicitly warns against this inference."),
    ]),
    dict(title="The noise inside a wall", passage="""A  A laboratory assistant testing microphones noticed that a dropped pencil sounded sharper in one room than in its neighbour. Both rooms were empty and shared a concrete floor. Only the partitions differed: one had recently been lined with panels made from pressed reeds. The observation prompted an investigation into how agricultural residues might affect indoor sound.

B  Rather than repeat the pencil experiment, researchers played a short burst of noise through a loudspeaker. They measured the time it took for the sound to fade in chambers lined with wool, reed or bare plaster. At high frequencies wool performed best. The reed panels absorbed more low-frequency energy than either alternative, provided a narrow air gap separated them from the wall.

C  The installers had left that gap to allow cables to pass behind the panels. When the samples were fixed directly to the surface, their advantage disappeared. A manufacturer subsequently offered to supply thicker sheets, but the researchers declined: increasing thickness would change two variables at once.

D  It would be premature to recommend the panels for concert halls. A small chamber cannot reproduce the distribution of sound around an audience. A trial in occupied classrooms, where clarity of speech matters more than musical richness, strikes me as a more useful next step.""", questions=[
        heading("A", sound[2], sound, "An unintended sound prompts research."),
        heading("B", sound[1], sound, "Three linings are tested against each other."),
        heading("D", sound[3], sound, "Room dimensions limit generalisation."),
        info("the rejection of an offer", "C", "Changing thickness would complicate the experiment."),
        info("a shared building feature", "A", "The rooms share a concrete floor."),
        short("What produced the controlled burst of sound?", "a loudspeaker|loudspeaker", "B replaces the falling pencil with a speaker."),
        sentence("At high frequencies the most effective material was ___.", "wool", "B ranks wool first."),
        summary("At lower frequencies, reed required an ___ behind it.", "air gap", "B conditions the result on spacing."),
        summary("Initially the space was intended for ___.", "cables", "C explains the installers’ purpose."),
        fact("The original rooms contained furniture.", "False", "A says both were empty."),
        view("The writer supports immediate use in concert halls.", "No", "D calls this premature."),
        view("The writer favours testing in classrooms with people present.", "Yes", "D proposes occupied classrooms."),
        view("The writer considers wool too expensive for schools.", "Not Given", "There is no opinion about cost."),
    ]),
    dict(title="A clock for the fishing fleet", passage="""A  For much of the nineteenth century the harbour clock served two publics. Merchants wanted it to agree with the railway timetable, while crews leaving before dawn wanted to know how long remained before high water. Since the tides did not keep railway hours, a committee commissioned a second dial in 1874. Its blue hand showed the estimated time until the next peak.

B  Historians once assumed the dial was driven by an elaborate mechanism hidden in the tower. A recently catalogued notebook lists payments to a watchman for adjusting it by hand each morning. The sum doubled on Sundays. Curiously, the accounts contain no entry for the purchase of tide tables.

C  An explanation surfaced in letters from a schoolteacher whose pupils observed the water against a painted post. Every Friday she sent a sheet of readings to the watchman. Gaps in the surviving series coincide with school holidays, although the watchman continued to receive his fee. He may have relied on older figures during those weeks.

D  To describe this arrangement as a failed attempt at automation would miss its social significance. Children who could scarcely read the railway timetable supplied information on which experienced sailors depended. I would welcome a reconstruction that made this exchange visible, even if the replica could never predict a single tide.""", questions=[
        info("a possible substitute for missing observations", "C", "Older figures are suggested."),
        info("different needs among clock users", "A", "Merchants and crews had different priorities."),
        info("a higher rate of pay", "B", "Sunday payments doubled."),
        short("When was the extra dial commissioned?", "1874", "A dates the decision."),
        sentence("A ___ hand indicated the time remaining.", "blue", "A gives the colour."),
        fact("The watchman adjusted the dial manually.", "True", "B records daily hand adjustment."),
        fact("The accounts list purchases of tide tables.", "False", "B explicitly says there is no entry."),
        fact("The watchman was related to the teacher.", "Not Given", "Letters establish contact alone."),
        summary("The children measured water levels against a ___.", "painted post|post", "C identifies the reference point."),
        summary("Readings were delivered every ___.", "Friday", "C describes weekly sheets."),
        summary("Breaks in the record matched ___.", "school holidays|holidays", "C links gaps to school closures."),
        mc("Which claim is tentative?", "Old data filled gaps", "‘May have’ signals uncertainty.", "Fees continued", "Old data filled gaps", "Pupils observed water"),
        view("The author sees educational value in a nonworking replica.", "Yes", "D values making the exchange visible."),
        view("For the author the chief lesson is failed automation.", "No", "D rejects that interpretation."),
    ]),
]

GENERAL = [
    dict(title="Community notices · Tool library", passage="""A  Membership desk. Bring photo ID and a recent bill showing your address. Residents aged eighteen or over can join free. Visitors can attend demonstrations but cannot borrow equipment. We issue cards immediately.

B  Booking online. Choose a collection slot before selecting equipment. Your basket expires after ten minutes. We hold confirmed bookings until closing time on the selected day. Call us if you need step-free access to the store.

C  Returns desk. Standard loans last five days. You can renew once by phone unless another member has reserved the item. Please wipe tools clean. Report damage even if the tool still works.

D  Saturday event. Our courtyard demonstration of bicycle maintenance starts at eleven. Bring a bicycle if you wish; we have two spare ones. In wet weather meet in the workshop behind reception. Children must come with an adult.""", questions=[
        heading("A", tools[2], tools, "A explains the membership requirements."),
        heading("B", tools[0], tools, "B covers online booking."),
        heading("C", tools[1], tools, "C gives renewal terms."),
        fact("Visitors may take equipment home.", "False", "A restricts borrowing."),
        fact("Cards are issued on the spot.", "True", "Immediately means without a wait."),
        fact("There is a fine for losing a card.", "Not Given", "A gives no replacement policy."),
        short("Which document proves where you live?", "recent bill|bill", "A asks for a bill showing the address."),
        sentence("Select a ___ before choosing tools.", "collection slot", "B sets the order."),
        summary("An unconfirmed basket lasts ___ minutes.", "ten|10", "B gives the expiry interval."),
        summary("Confirmed items are kept until ___.", "closing time", "B distinguishes bookings from baskets."),
        info("a request to disclose faults", "C", "Damage must be reported."),
        mc("When is renewal refused?", "Another booking exists", "C protects the next borrower.", "The item is clean", "Another booking exists", "You call by phone"),
        short("Where does the event move in rain?", "the workshop|workshop", "D specifies the wet-weather venue."),
    ]),
    dict(title="Workplace · Joining the field team", passage="""A  Induction runs on your first two mornings. Collect a temporary pass at reception before going upstairs. Take the lift to the third floor and report to the training room. Your supervisor will meet you there after the safety film.

B  Protective clothing. Boots are supplied on site. If you require a different size, contact Stores before Tuesday. You may wear your own jacket provided it has reflective strips. Helmets must be returned at the end of each shift.

C  Travel claims. Keep original receipts for rail fares. Photograph them as a backup, as the finance team cannot process images alone. Submit claims by the fifteenth for payment that month. Meals are covered only for overnight trips.

D  Shift exchanges. Agree a swap with a colleague who holds the same licence. Both employees must then sign the request. The change only takes effect when the duty manager approves it. An updated rota will appear on the staff portal.""", questions=[
        info("a qualification shared by two employees", "D", "Both need the same licence."),
        info("a deadline affecting reimbursement", "C", "The fifteenth determines payment timing."),
        info("the return of safety equipment", "B", "Helmets are handed back each shift."),
        short("What must new staff collect first?", "temporary pass|pass", "A directs staff to reception."),
        sentence("Training takes place on the ___ floor.", "third|3rd", "A gives the lift destination."),
        fact("Supervisors meet recruits before the film.", "False", "A says after the film."),
        fact("Staff can use a suitable personal jacket.", "True", "B permits reflective jackets."),
        fact("Boots are replaced annually.", "Not Given", "B gives no replacement schedule."),
        summary("Send size requests to ___.", "Stores", "B names the department."),
        summary("Personal jackets need ___.", "reflective strips", "B sets a visibility requirement."),
        mc("What is sufficient evidence for rail claims?", "Original receipts", "C rejects photos alone.", "Original receipts", "Photos alone", "A timetable"),
        short("Which trips qualify for meal costs?", "overnight trips|overnight", "C limits meal coverage."),
        sentence("The revised schedule appears on the ___.", "staff portal|portal", "D identifies the publication channel."),
    ]),
    dict(title="Feature · The repair table", passage="""A  When I first visited the repair table in Brook Street market, I expected a queue of people handing over broken appliances. Instead I found a retired engineer holding a torch while a teenager dismantled a radio. The owner does the work here. Volunteers explain how to proceed and intervene only if a step would be unsafe.

B  At first the organisers recorded success by counting objects that worked at the end of a session. A kettle repaired three times in a month could therefore earn three ticks. Last spring they began calling owners six weeks after each visit. Half of those contacted said they had subsequently tackled another repair alone.

C  One visitor brought a lamp whose unusual switch was no longer made. Although the lamp went home broken, the visitor sold its glass shade to a theatre company for twice the original price of the whole lamp. The proceeds bought a set of screwdrivers for the table.

D  I would resist calls to turn the table into a fast repair service. A professional could certainly clear the queue more quickly. Yet the hesitation before someone opens a familiar object for the first time is precisely what the market offers room for. A little patience today may save a journey back next month.""", questions=[
        heading("A", repair[1], repair, "Visitors learn through doing."),
        heading("B", repair[2], repair, "Follow-up calls assess later outcomes."),
        heading("C", repair[0], repair, "A broken lamp still generated income."),
        fact("The engineer dismantled the radio.", "False", "The teenager did the work."),
        fact("The same appliance could count several times.", "True", "B gives the kettle example."),
        fact("Every owner answered the follow-up call.", "Not Given", "Only those contacted are discussed."),
        summary("The organisers waited ___ weeks before calling.", "six|6", "B states the interval."),
        summary("Half the respondents had tried another ___ independently.", "repair", "B says they tackled another repair alone."),
        short("Which lamp part was unavailable?", "switch|unusual switch", "C says production had stopped."),
        sentence("Money from the sale paid for ___.", "screwdrivers", "C names the new tools."),
        info("a safety exception", "A", "Volunteers intervene for unsafe steps."),
        mc("Who purchased the shade?", "A theatre company", "C identifies the buyer.", "The engineer", "A theatre company", "A market trader"),
        view("The writer wants to prioritise speed.", "No", "D resists conversion to a fast service."),
        view("The writer thinks patience may reduce repeat visits.", "Yes", "D suggests a future journey may be saved."),
    ]),
]
