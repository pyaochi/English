"""Long versions of the six preparation texts, with their existing evidence keys."""
from .reading import ACADEMIC, GENERAL, fact, view, info, mc, sentence, short, summary


def expand(sections, blocks):
    result = []
    for section, block in zip(sections, blocks, strict=True):
        paragraphs = section["passage"].split("\n\n")
        passage = "\n\n".join(a + " " + b for a, b in zip(paragraphs, block.split("\n\n"), strict=True))
        result.append(dict(section, passage=passage))
    return result


READER = {
    "academic": expand(ACADEMIC, [
        """The change sounds straightforward, yet it involved a substantial shift in the unit of analysis. In a conventional inventory, a tree at the far end of an inaccessible garden contributes as much as a specimen of the same size beside a busy pavement. In the researchers’ new account, the value assigned to each patch of shade would vary throughout the day. A tree outside a school might shelter hundreds of families for fifteen minutes and barely a dozen people for the rest of the morning. Moreover, a shadow crossing the carriageway at midday might fall on precisely the spot where those families gathered in the afternoon. A static picture taken at the moment of maximum sunlight would miss this useful coincidence.

To understand the discrepancy, consider what happens to someone standing beside a brick wall on a summer evening. Long after the air has begun to cool, the wall continues to release energy acquired during the day. A standard weather station is deliberately shielded from such influences. This makes its observations comparable with those collected elsewhere, but it also removes a component of the experience that interests the pedestrian. In Marden the investigators used small black globes alongside the conventional thermometers. Their dark surfaces responded to energy arriving from several directions, including reflections from shop windows. The team repeated the exercise on an overcast morning and found almost no difference between the two stops. The apparent advantage of the trees was highly dependent on the conditions in which it was measured.

In an attempt to reconstruct the decision, the investigators invited a group of volunteers to draw their routes on transparent sheets. They then laid these drawings over a sequence of hourly shadow maps. Some routes that had seemed inexplicable on a street plan became entirely reasonable once the movement of the sun was taken into account. Others presented new puzzles. An elderly resident, for instance, crossed the road twice to reach a bench that was in full sunlight. Asked about the choice, she explained that from this position she could see an approaching vehicle early enough to get to her feet. A sheltered bench behind a bend offered no such reassurance. The interviews suggested that even a very detailed thermal model would predict only a fraction of the choices made on the street.

There is also a question of fairness. A programme directed entirely by counts of current users might reward streets that already provide a tolerable environment. The absence of pedestrians from a particularly exposed stretch could itself be evidence of a need for intervention. One relatively inexpensive experiment would be to erect temporary awnings at a selection of unpopular stops and count arrivals on foot before and after installation. If the numbers rose without a corresponding decline at neighbouring stops, that would suggest that some people had previously abandoned the bus altogether. Such evidence would give a council a sounder basis for spending a limited planting budget than a promise to raise the percentage of green visible from the air.""",
        """The assistant had been preparing equipment for a study of speech recognition. The rooms had been chosen because their dimensions were sufficiently similar to permit simultaneous trials with different groups of listeners. The new lining had been installed for an entirely unrelated reason: a local cooperative wanted somewhere to display a product developed from the material left after the annual clearance of drainage channels. Until then the cut stems had been piled beside the water and eventually burnt. Finding a customer for even part of the harvest would help pay for the clearance. Nobody involved in the arrangement had made any claim about the acoustic properties of the display.

The distinction between frequency ranges is worth considering. A short, sharp noise contains energy across a wide spectrum, and the components of that noise need not disappear at the same rate. A room in which the higher components linger can give the impression of brightness, even when the energy remaining overall is relatively modest. Conversely, a room that suppresses these components may leave a persistent low rumble. Reporting a single decay time for each sample would have concealed the most interesting feature of the experiment. The researchers therefore published separate curves for six bands of frequencies, together with the variation between repeated measurements. At the upper end of the range the curves for two batches of reed were almost indistinguishable.

What appeared to matter was the ability of the panel to move slightly. When a low note sounded, the flexible surface and the cushion of air behind it behaved rather like a spring carrying a small mass. Friction within the material dissipated some of the energy of this movement. This interpretation led to a further prediction. If the depth of the cavity changed while the panel itself remained unaltered, the frequency at which absorption was greatest should shift. To investigate this possibility, the team built a frame that could slide along a pair of rails. The results broadly supported the prediction, though the effect was less pronounced near the corners of the chamber. A second laboratory is now examining whether the stiffness of the frame accounts for that anomaly.

In a school, an equally important question is how a surface changes with use. A board at shoulder level acquires drawing pins, layers of paint and occasionally a considerable collection of paper. Any of these additions might alter its response to vibration. Measurements taken immediately after installation would tell a school very little about the environment in which pupils would actually spend the following years. I would therefore retain a few untreated reference rooms and repeat the observations throughout an academic year. Teachers could record how often they had to repeat instructions, while independent listeners could attempt to identify words spoken from different positions. Agreement between these practical observations and the measurements would be far more persuasive than a striking demonstration with a pencil.""",
        """The minutes of the committee reveal how difficult it was to agree on a design. A proposal to display the expected hour of high water in ordinary numerals was rejected because it required the viewer to perform a calculation. A boatman carrying a load along the quay should, one member argued, be able to decide at a glance whether to hurry. The preferred design therefore represented the dwindling time available as a progressively smaller arc. A sketch in the margin shows a broad wedge of colour that would have been visible from the opposite bank. Whether the painter ever followed this detail of the sketch is uncertain. In the earliest photograph the face of the instrument is almost entirely white.

The notebook had escaped attention because the library described it as a record of expenditure on street lighting. Most pages indeed concern the purchase of oil and the replacement of broken lanterns. The relevant entries are squeezed into a narrow column headed simply ‘other duties’. Their identification rests on a comparison with a surviving receipt bearing both the signature of the watchman and a drawing of the distinctive hand. The amounts agree to the penny. This small discovery illustrates the difficulty of reconstructing the labour behind a public instrument. The tower and its fittings appear prominently in civic histories, whereas the people who made the display reliable are scattered across documents created for quite different purposes.

The classroom exercise had begun as a lesson in fractions. Each child was required to estimate the position of the water between two marks and then compare the estimate with those of classmates. The teacher was particularly interested in disagreements on windy days, when successive waves might carry the surface across several divisions. She instructed the children to observe for a fixed interval before committing a figure to paper. That practice has given modern readers an unusually clear account of how the observations were produced. By contrast, the official harbour register presents a neat column of figures without any indication of the conditions under which they were obtained. Precision on the page is a poor guide to the care exercised on the quay.

One possibility would be to display successive versions of the same observation. Visitors could start with a page of individual estimates, consider how the teacher selected a representative figure and finally decide where the hand should point. They would discover how many judgements lay between a wave striking a post and a sailor making a decision. A further attraction of this approach is that it leaves space for uncertainty. Where a sheet is missing, the visitor would have to choose whether to use an older observation or leave the dial blank. The historical record does not entitle us to resolve every such choice on the watchman’s behalf. It does, however, allow us to appreciate the ingenuity required to keep two very different kinds of time in view.""",
    ]),
    "general": expand(GENERAL, [
        """The desk is inside the main entrance to the community hall, next to the lift. We can accept a digital copy of your household document on your phone, provided the whole page is visible. Please bring the original identity document, as photographs of it cannot be accepted. If you have just moved into the district and have no household accounts yet, ask a member of staff about the alternative arrangements for new tenants. Members of the same household should apply separately. The person named on the account must be present whenever equipment is collected.

Use the calendar to see availability over the coming fortnight. A grey square means all appointments have been taken, even if the item itself is showing as available. During busy periods you may find that a later date offers a wider choice. Once you have pressed Confirm, wait for a reference number to appear before closing the page. Make a note of it in case the email fails to arrive. If you change your mind, follow the cancellation link in the message so that someone else can use your slot. There is no need to contact us separately.

Large items should be brought to the loading bay on Mill Lane. For everything else, use the main counter during staffed hours. Please resist the temptation to leave equipment outside if you arrive early. You remain responsible for it until a volunteer has scanned the label and issued a receipt. A brush and a supply of dry cloths are available in the entrance hall. Avoid using water on electrical items. If a detachable part is missing, leave the rest of the kit with us while you look for it at home.

This week’s guest is a mechanic from the local racing club. She will show how to adjust a saddle, check the brakes and deal with a puncture on the road. A second volunteer will interpret the session in sign language. Places in the front row are reserved for people who need a clear view of the interpreter. The session lasts approximately ninety minutes, with a short break for refreshments. Admission is by donation and all proceeds will help to buy a new pump for the community repair stand.""",
        """Attendance is recorded at the beginning of each session. Anyone delayed by transport problems should ring the office rather than sending a message to a colleague. The first session covers emergency procedures and includes a short walk around the site. On the following day you will work in pairs to practise using the handheld radios. No prior experience is assumed. A printed copy of the handbook will be waiting at your desk. You may take it home, but please bring it back for the practical assessment at the end of the week.

Each locker contains a numbered bag for clothing that needs to be washed. Leave full bags in the collection area by the end of the working week. Do not take company clothing to an outside laundry, as some detergents can reduce its resistance to water. For assignments near the river, additional equipment will be issued by the team leader at the start of the day. Allow an extra ten minutes for fitting. Anyone who wears glasses should request a suitable pair of safety goggles when collecting their kit.

Where several employees travel together, the person who paid should make a single application and list the other travellers in the space provided. Enter each date separately, even if you bought several tickets at once. The system will automatically calculate the amount due. Check this figure against your own records before selecting Send. If the two figures differ, save the application and ask Finance for advice. Once an application has been authorised, any adjustment will appear as a separate entry on the following month’s statement. Personal journeys made during a period of leave cannot be included.

The form is in the shared folder under Staffing. Requests received fewer than forty-eight hours before the earlier shift may be declined, even where both parties are willing. Until confirmation arrives you should continue to plan for your original hours. A verbal agreement with the team leader is insufficient. For emergencies occurring outside office hours, use the telephone number printed inside the cover of your handbook. The person on call will arrange temporary cover and advise you what to do next. Do not use this number for routine enquiries about next month’s schedule.""",
        """The table itself is an old door laid across two wooden stands. A strip of white tape divides the surface into areas for separate jobs, and a row of jars at the back holds the tiny pieces that have a habit of escaping onto the pavement. When I asked which jar belonged to the teenager, he pointed to a drawing he had made of the inside of the radio. Each screw had a number on the drawing and a corresponding piece of tape on the glass. He had learnt this trick from a visitor who repaired watches for a living. The engineer, it turned out, had only just begun to use it himself.

That figure attracted a good deal of attention in the local paper. It deserves a little caution, however. A person who has just managed to get a toaster working may be especially keen to talk about it, whereas someone whose toaster has stopped working again might prefer to forget the whole business. The volunteers have begun to keep a second record in the form of a large sheet of paper pinned to the wall behind the table. Anyone passing can add a mark beside one of several drawings showing what happened to an object after a visit. There is even a picture of a question mark for people who put the object in a cupboard and never tried it again.

The story has become something of a favourite among the volunteers because it challenges the idea that a repair must restore an object to its original use. On the morning I visited, a woman arrived with a wooden box that had once held a small sewing machine. The machine had disappeared long ago, leaving a beautifully fitted interior full of awkward little compartments. Within an hour she had worked out how to remove two dividers and turn the box into a travelling case for her painting materials. The pieces of wood went home with another visitor who wanted to replace a missing section of a model railway platform.

There is a practical limit to patience, of course. On busy mornings people who arrive after ten can face a wait of more than an hour. The organisers have experimented with a system that lets visitors leave a phone number and wander around the market until a place becomes free. It certainly makes the queue look shorter. Yet something is lost when people disappear to do their shopping. It was while waiting for his own turn, after all, that the teenager met the watch repairer. Perhaps the best investment the group could make now would be a second table, with a few chairs around it, where those waiting could spread out their puzzles and see what their neighbours had brought along.""",
    ]),
}

# Unlettered source material supplies context for the notices and articles.
def preface(track, section, text):
    page = READER[track][section]
    page["passage"] = text + "\n\n" + page["passage"]


preface("academic", 0, """Field report · The following account describes an attempt to measure the apparent benefits of urban planting. The author spent two months accompanying a research group on its visits to the city and subsequently observed a planning meeting at which the initial findings were presented. The report reflects the author’s interpretation of the project.""")
preface("general", 0, """Community hall directory · Getting here

The nearest bus stop is outside the pharmacy on Station Road. Services from the city centre call there every twenty minutes until six in the evening. To reach the hall, take the alley beside the pharmacy and continue past the allotments. The entrance is on your left, beyond the row of recycling bins. Cyclists are welcome to use the covered racks by the side entrance. Bring your own lock and remember to remove lights and other detachable accessories before leaving your bicycle.

Please note that parking on Mill Lane is restricted to loading and unloading between eight and ten each morning. The nearest public car park is beside the swimming pool. Visitors with limited mobility may arrange to be dropped off in the courtyard by calling the caretaker at least a day ahead. During events, a steward will direct drivers to a suitable space. The courtyard must be kept clear for emergency vehicles at all other times.

The following four notices are displayed in the entrance hall. For questions asking for a paragraph letter, choose from A to D below.""")
preface("general", 1, """Welcome to North Valley Field Services

Our teams work across the region to maintain paths, bridges and public access to woodland. During your first month you will accompany an experienced team member on a series of visits to different locations. These visits will help you decide which area you would like to specialise in. At the end of the month your supervisor will arrange a meeting to discuss your preferences and any further training you may need.

Your welcome pack includes a map of the main office, a list of telephone extensions and a calendar of public holidays. Check that the name on the front of the envelope is correct. The details printed here will also appear on your permanent identification badge. Let us know about any corrections by the end of your first week.

Every employee has access to a confidential advice line staffed by independent counsellors. You can use this service to discuss a personal matter or a concern arising from work. Calls are free from company telephones. If you would prefer to meet someone in person, an adviser visits the main office on the last Wednesday of each month. Appointments can be made through the advice line without involving your supervisor.

Read the four extracts from the staff handbook below. They explain the arrangements that you are most likely to need during your first few weeks with us.""")
preface("general", 2, """Local life · Every month a reader visits a community project and reports on an idea that other towns might want to try. This month our correspondent spends a Saturday morning with the volunteers at a market stall where the usual rules of customer service have been turned upside down.""")

# Retain the headings and selected anchor items, then assess the longer material.
READER["academic"][0]["questions"] = ACADEMIC[0]["questions"][:3] + [
    fact("The conventional inventory discounts trees on private land.", "False", "A gives equal credit to the inaccessible garden and the pavement."),
    fact("The researchers counted families at every school in the city.", "Not Given", "A gives a hypothetical school example without describing survey coverage."),
    fact("On a cloudy morning the difference between the stops was small.", "True", "B reports almost no difference under overcast conditions."),
    sentence("Standard weather stations use shielding to make results ___ with those from other locations.", "comparable", "B explains why standard stations exclude local influences."),
    summary("Instruments with dark surfaces picked up ___ from shop windows.", "reflections", "B describes the black globes and reflected energy."),
    summary("Volunteers drew their journeys on ___.", "transparent sheets", "C describes overlaying routes on maps."),
    mc("Why did one passenger select an exposed seat?", "It gave advance warning of the bus", "C says an early sighting gave her time to stand.", "It shortened her walk", "It gave advance warning of the bus", "It was near a crossing"),
    info("a trial involving removable shelter", "D", "The author suggests temporary awnings."),
    view("The author thinks low current use can indicate a need for shade.", "Yes", "D suggests poor conditions may deter walkers."),
    view("The author would count additional arrivals as new users without checking nearby stops.", "No", "D requires checking for a decline elsewhere."),
]
READER["academic"][1]["questions"] = ACADEMIC[1]["questions"][:3] + [
    info("a proposal to keep comparison sites unchanged", "D", "The proposed school trial retains untreated rooms."),
    info("an alternative to destroying agricultural waste", "A", "Using cut stems in panels avoids burning them."),
    short("What ability was the original experiment intended to investigate?", "speech recognition", "A describes the assistant’s preparations."),
    fact("The cooperative claimed its lining would improve sound quality.", "False", "A explicitly rules out any acoustic claim."),
    sentence("At high frequencies the two batches of reed produced almost identical ___.", "curves", "B compares the two plotted batches."),
    summary("The suspended surface behaves like a ___ carrying a mass.", "spring", "C compares the cushion and panel to a spring system."),
    summary("Energy is dissipated by ___ within the material.", "friction", "C identifies the loss mechanism."),
    summary("To adjust the cavity depth the researchers moved a frame along ___.", "rails", "C describes the sliding frame."),
    view("The writer expects an initial measurement alone to predict the long-term classroom experience.", "No", "D discusses surfaces changing in use."),
    view("The writer thinks paper affects vibration more than paint does.", "Not Given", "D suggests both might matter without ranking them."),
]
READER["academic"][2]["questions"] = [
    info("a difference between a drawing and a photograph", "A", "The wedge of colour is absent from the photograph."),
    info("the educational origin of a measurement project", "C", "The class was studying fractions."),
    info("a mistaken impression created by a catalogue entry", "B", "The notebook was classified under lighting costs."),
    mc("Why did the committee reject ordinary numerals?", "They required mental arithmetic", "A boatman needed a decision at a glance.", "They faded quickly", "They required mental arithmetic", "They looked too similar to railway signs"),
    sentence("The time left was to be represented by a shrinking ___.", "arc", "A describes the preferred visual system."),
    fact("The notebook contains mainly expenses for lanterns and oil.", "True", "B confirms most pages relate to street lighting."),
    fact("The receipt and the notebook gave different totals for the same payment.", "False", "B says the amounts agree to the penny."),
    fact("The watchman drew the hand on the receipt himself.", "Not Given", "His signature does not identify the artist."),
    summary("The teacher paid special attention to disagreements on ___ days.", "windy", "C explains how waves created discrepancies."),
    summary("Before writing a figure the pupils watched for a ___.", "fixed interval", "C specifies a common period of observation."),
    short("Which official source lacks a description of observation conditions?", "harbour register", "C contrasts the school account with the register."),
    mc("What would a visitor do when a sheet was missing?", "Make a choice under uncertainty", "D offers a choice between older data and a blank display.", "Calculate an exact tide", "Consult the railway timetable", "Make a choice under uncertainty"),
    view("The author believes the surviving record explains every historical decision.", "No", "D explicitly limits what can be resolved."),
    view("The author admires the ingenuity of those who reconciled the two time systems.", "Yes", "D ends by acknowledging their ingenuity."),
]
READER["general"][0]["questions"] = GENERAL[0]["questions"][:3] + [
    short("Which shop is beside the alley leading to the hall?", "pharmacy|the pharmacy", "The directory places the alley next to the pharmacy."),
    sentence("The covered cycle racks are near the ___.", "side entrance", "The directory describes cycle access."),
    fact("Anyone can park on Mill Lane at nine in the morning.", "False", "Only loading and unloading are permitted then."),
    fact("The swimming pool car park is free for members.", "Not Given", "The notice identifies the location without giving prices."),
    fact("Members sharing an address must each apply individually.", "True", "A requires separate applications."),
    mc("What can be shown as an image on a phone?", "A complete household document", "A permits a whole digital page but requires original ID.", "A complete household document", "A photograph of ID", "Another member’s card"),
    summary("A grey square means there are no remaining ___.", "appointments", "B says all appointments have been taken."),
    summary("Record your ___ before leaving the booking page.", "reference number", "B advises making a note in case email fails."),
    info("a warning against using water", "C", "C gives cleaning instructions for electrical items."),
    short("What communication method will the second volunteer use?", "sign language", "D describes the interpreter."),
]
READER["general"][1]["questions"] = [
    short("When are individual preferences discussed? Give the period after ‘the end of your first’.", "month", "The welcome message schedules a meeting after the first month."),
    sentence("Your printed name will also be used on your permanent ___.", "identification badge", "The welcome pack explains the need for corrections."),
    fact("A supervisor must arrange appointments with the visiting adviser.", "False", "Staff can arrange these without a supervisor."),
    fact("Counsellors can be contacted free of charge on company telephones.", "True", "The advice line is free from company phones."),
    fact("The adviser also holds online appointments every week.", "Not Given", "Only telephone and monthly visits are described."),
    info("a possible loss of protection after cleaning", "B", "Detergent may reduce water resistance."),
    info("an exception for short-notice emergencies", "D", "The number in the handbook is for emergencies."),
    info("a procedure for resolving mismatched figures", "C", "Save and contact Finance before sending."),
    summary("On day two recruits practise using ___ in pairs.", "handheld radios|radios", "A describes the second session."),
    summary("Bring the handbook back for the ___.", "practical assessment|assessment", "A identifies the end-of-week activity."),
    sentence("River teams should allow an extra ___ minutes for fitting.", "ten|10", "B specifies ten additional minutes."),
    mc("Who submits a shared travel claim?", "The person who paid", "C requires a single claim listing everyone.", "The team leader", "Each traveller", "The person who paid"),
    sentence("Before approval you should still plan for your ___ hours.", "original", "D says verbal agreement is insufficient."),
]
READER["general"][2]["questions"] = GENERAL[2]["questions"][:3] + [
    short("What object serves as the work surface?", "door|old door", "An old door rests on wooden stands."),
    sentence("The teenager used a numbered ___ to keep track of screws.", "drawing", "Numbers link the drawing and the jars."),
    fact("The engineer had used the teenager’s system for many years.", "False", "A says the engineer had just begun."),
    fact("The organisers paid for advertising in the local paper.", "Not Given", "Coverage does not establish payment."),
    mc("Why does the writer treat the survey result cautiously?", "Successful visitors may be keener to respond", "B describes a possible response bias.", "The survey was expensive", "Successful visitors may be keener to respond", "The calls were anonymous"),
    summary("Visitors uncertain of an outcome can mark the picture of a ___.", "question mark", "B describes this symbol for untested objects."),
    summary("A wooden box was adapted to carry ___.", "painting materials", "C describes the new travelling case."),
    sentence("The spare wood helped another visitor restore a model ___.", "railway platform", "The model platform needed a replacement section."),
    info("a way of leaving the queue temporarily", "D", "Visitors can provide a phone number."),
    view("The writer considers waiting to be entirely unproductive.", "No", "The watch repairer and teenager met in the queue."),
    view("The writer sees value in giving waiting visitors their own workspace.", "Yes", "D recommends another table and chairs."),
]
