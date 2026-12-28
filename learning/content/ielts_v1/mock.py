"""Fixed form 1. Keep the order stable for saved examinations."""
from .listening import form, location, mc, note, q, sentence


def person(prompt, answer, why):
    return q("Match each responsibility to a speaker", prompt, answer, why, ["Nora", "James", "Tutor"])


AUDIO = [
    dict(title="Boat hire reservation", questions=[
        form("Surname: Ruth ___", "Bellamy", "Ruth spells her surname with a double L."),
        form("Date: ___ June", "14|14th|fourteenth", "They settle on Sunday because Saturday is restricted."),
        form("Total number of people: ___", "6|six", "Three adults and three children; Ruth’s husband is working."),
        form("Meeting point: the ___", "lighthouse", "The instructor takes them from there to the office."),
        form("Deposit: £___", "20|twenty", "Ninety is the full price."),
        mc("Why does Leo recommend going towards the island?", "Avoiding a delay", "There is no lock in this direction.", "A cheaper bakery", "Avoiding a delay", "A shorter walk"),
        sentence("Leo suggests bringing a ___ from home.", "picnic", "The nearby shop closes on Sundays."),
        note("Children: bring a ___ for protection", "hat", "Life jackets are supplied; the front is uncovered."),
        note("Turn in just beyond the ___", "red bridge|bridge", "Ignore the sign to the old harbour."),
        note("Latest return: ___ pm", "4:30|4.30|four thirty|430", "Return half an hour before five."),
    ]),
    dict(title="Oak Mill visitor tour", questions=[
        mc("Why did the farmer choose this site?", "Consistent water supply", "The stream never dried up.", "Access to markets", "Consistent water supply", "Nearby workers"),
        note("Best-known railway product: ___", "blankets", "Sacks were made earlier."),
        mc("What prevented residential conversion?", "Structural costs", "Removing machinery meant rebuilding.", "Resident objections", "Lack of buyers", "Structural costs"),
        note("Main fundraising events for purchase: ___", "concerts", "The council paid towards roofing later."),
        note("Public demonstration today: ___ pm", "3:30|3.30|three thirty|330", "A school visit shifted the public slot."),
        location("Lockers", "F", "Immediately right from the south gate."),
        location("Tea room", "A", "Left just before the clock tower."),
        location("Weaving room", "D", "East end of the cross path."),
        location("Printing class", "C", "West end opposite weaving."),
        location("Shop", "B", "East of the clock tower."),
    ]),
    dict(title="Food waste project", questions=[
        mc("Why did the manager reject charging by weight?", "Longer queues", "Weighing each meal would slow service.", "Lost revenue", "Longer queues", "Staff shortages"),
        mc("What was the drawback of posters?", "Short-lived results", "The effect disappeared after a fortnight.", "High design costs", "Low visibility", "Short-lived results"),
        mc("What inspired James to consider smaller dishes?", "Eating elsewhere", "His brother’s college used small bowls.", "Eating elsewhere", "A hospital study", "The tutor’s advice"),
        sentence("To count customers James suggests using the number of ___.", "receipts", "A single payment can cover many plates."),
        note("Total planned data collection: ___ weeks", "6|six", "Two complete three-week menus are needed."),
        person("Borrow measuring equipment", "James", "James offers to visit chemistry."),
        person("Brief the kitchen team", "Nora", "Nora knows them from working Saturdays."),
        person("Write a letter on privacy", "Tutor", "The tutor volunteers to support the ethics form."),
        person("Prepare graphs", "Nora", "Nora wants practice for her dissertation."),
        person("Draft a reply to complaints", "James", "The tutor will comment on James’s draft."),
    ]),
    dict(title="Artificial light at sea", questions=[
        note("High cliffs: risk of being hidden by ___", "cloud|clouds", "High sites can be obscured even on clear beaches."),
        note("Coal: signal sometimes blocked by ___", "smoke", "Wind could carry smoke across the light."),
        note("Copper mirror: surface layer of ___", "silver", "Silver coated the copper."),
        note("Energy loss in thick glass through ___", "absorption", "Light loses energy within the material."),
        note("New design: lens divided into concentric ___", "rings", "The rings move towards a common plane."),
        note("Coloured filters reduced beam ___", "intensity", "Colour weakened the signal."),
        note("Flash pattern controlled by the ___ of panels", "spacing", "Spacing determines the gaps between flashes."),
        note("Reference documents showing flash patterns: ___", "charts", "Sailors compared timed flashes with charts."),
        note("Early mechanism powered by a falling ___", "weight", "A clock-like drive required winding."),
        note("Historical evidence of temporary faults: ___ from captains", "complaints", "Brief failures could escape inspection."),
    ]),
]

WRITING = {
    "academic": "The table compares annual passenger journeys (millions) on three routes in Bay City. Summarise the main features and make comparisons where relevant.",
    "general": "You attended a weekend course at a community centre. Write to the centre manager. Describe what you enjoyed, explain a difficulty you experienced with the facilities and suggest a specific improvement. Begin ‘Dear Sir or Madam,’.",
    "essay": "Some people think employers should pay for workers to learn new skills. Others believe individuals should fund their own education. Discuss both views and give your own opinion. Support your answer with reasons and relevant examples.",
}
TABLE = [["Route", "2005", "2015", "2025"], ["Bus", "48", "42", "36"],
         ["Rail", "18", "30", "54"], ["Ferry", "6", "9", "9"]]
INTERVIEW = [
    ("Introduction and interview", 270, [
        "Good morning. What would you like me to call you?",
        "Let's talk about your daily routine. What do you usually do first in the morning?",
        "Which part of the day do you look forward to most?",
        "How does your routine change at weekends?",
        "Did you have more free time when you were younger?",
        "Now let's talk about gifts. What sort of gifts do you like giving?",
        "Do you prefer to choose a gift alone or with someone else?",
        "What was the last gift you received?",
        "Would you like to make a present by hand? Why or why not?"]),
    ("Individual long turn", 210, [
        "Describe something you repaired or had repaired. Say what it was, how it was damaged, who repaired it and why it was worth repairing.",
        "Would you try to repair a similar item yourself in future?"]),
    ("Discussion", 300, [
        "Why do people sometimes replace things that could easily be repaired?",
        "How have attitudes towards old possessions changed across generations?",
        "Should schools teach practical repair skills alongside academic subjects?",
        "What responsibilities should manufacturers have for products after they sell them?",
        "Could laws encouraging repairs have unintended consequences for smaller businesses?",
        "How might new technology affect the lifespan of household objects?"]),
]
