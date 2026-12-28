"""Original tasks and teaching examples. Band labels describe illustrative language only."""

CHARTS = [
    ("line", "Line graph", "Daily bike hires at two stations, 2020–2024",
     "Compare the starting gap, the crossover and the final gap. Use ‘rose by’ for a change and ‘rose to’ for an endpoint.",
     "Station A overtook B between 2022 and 2023, ending the period with twice as many hires."),
    ("bar", "Bar chart", "Weekly study hours by subject in two classes",
     "Group subjects by which class studied longer. A difference of two hours is an absolute gap, not two percent.",
     "Class B devoted twice as much time to art as Class A, whereas the pattern was reversed for maths."),
    ("pie", "Pie chart", "Household spending by category in 2025",
     "Group small slices and compare their combined share with the largest. Use ‘accounted for’ with a proportion.",
     "Housing alone accounted for the same share as food and transport combined."),
    ("table", "Table", "Branch loans and active members in April",
     "Compare totals first, then loans per member. Keep counts and rates separate.",
     "North issued the most books, but each member at East borrowed six on average, compared with four at North."),
    ("maps", "Maps", "Riverside square before and after redevelopment",
     "Orient the reader using the river. Group changes by location and identify what remained. Avoid guessing why the council acted.",
     "While the bridge remained in the south-east corner, a garden replaced the car park across the square."),
    ("process", "Process", "How used cotton becomes insulation",
     "Give the start and end points, identify the rejected material, then follow the sequence. Use passive verbs when the operator is unknown.",
     "Once the metal fittings have been removed, the fabric is shredded and blended with a binding fibre."),
    ("diagram", "Diagram", "Cross-section of a passive solar dryer",
     "Describe the layout before following the airflow. Explain how the components interact using ‘as’ and ‘through’.",
     "As air warms above the dark plate, it rises through the mesh trays and leaves via the roof vent."),
]
LETTERS = [
    ("formal", "Formal letter", "Write to the rail company about a cancelled train. Identify your service, explain the consequences and request compensation.",
     "Use Dear Sir or Madam and Yours faithfully for an unknown recipient. Specify a remedy and provide evidence.",
     "I would be grateful if you could reimburse the additional fare shown on the enclosed receipt."),
    ("semi-formal", "Semi-formal letter", "Ask your manager, Ms Chen, to adjust your shifts. Explain why, propose a timetable and describe how you will cover urgent work.",
     "Open with Dear Ms Chen. Combine a polite request with a practical offer. Close with Yours sincerely.",
     "If I could start an hour earlier on Tuesdays, I would still be available for the morning handover."),
    ("informal", "Informal letter", "Invite a friend to stay for a local festival. Describe the event, suggest travel arrangements and explain what to pack.",
     "Use your friend’s first name and a warm sign-off. Contractions sound natural. Give a reason for each suggestion.",
     "Bring your old boots because we’ll be dancing in a field, whatever the weather!"),
]
ESSAYS = [
    ("opinion", "Opinion essay", "Cities should make all bus journeys free. To what extent do you agree or disagree?",
     "State the extent of agreement. Develop a benefit, test a limitation against it and return to your position.",
     "I favour free travel for low-income residents, but a universal subsidy would leave too little money for frequent services."),
    ("discussion", "Discussion essay", "Some people favour practical training at university; others prefer theoretical study. Discuss both views and give your opinion.",
     "Explain the strongest reason behind each view. Judge both using the same test, such as adaptability over a career.",
     "A placement teaches a trainee to use today’s tools, whereas theory may help her evaluate tomorrow’s."),
    ("advantages", "Advantages and disadvantages", "More employees work remotely from another country. Do the advantages outweigh the disadvantages?",
     "Weigh the scale and duration of effects. A list of benefits and costs leaves the central judgement unanswered.",
     "For teams that handle emergencies, delays at every shift change can outweigh a one-off saving on recruitment."),
    ("problem", "Problem and solution", "Many towns have empty shops in their centres. What problems does this create and how can they be addressed?",
     "Pair each problem with an action, a responsible actor and a reason it could work. Keep causes distinct from consequences.",
     "Short leases could attract new traders, restoring foot traffic that neighbouring cafés depend on."),
    ("two-part", "Two-part essay", "Why are adults returning to evening classes? How should colleges respond to this trend?",
     "Give a brief answer to both questions in the introduction. Use one paragraph per question and link the response to the motivation.",
     "Because many learners need a qualification while working shifts, colleges should offer the same workshop on two evenings."),
]

SPEAKING = [
    ("interview", "Part 1 · Introduction and interview", 5,
     ["Where do you live? What do you like about the area?", "How do you normally travel around it?",
      "Did you travel differently as a child?", "What would you change about your neighbourhood?"],
     "Answer directly, then add a small memory or reason. Switch from present habits to ‘used to’ for past routines.",
     "I live near the harbour. I particularly like the early mornings, when the market traders are setting up."),
    ("place", "Part 2 · A useful place", 2,
     ["Describe a public place where you learnt something. Say where it was, when you went, who helped you and why the experience mattered."],
     "Write four cues: setting, person, incident, consequence. Spend most of your turn on the incident. Finish by explaining what changed.",
     "I had walked past the workshop for years before a broken wheel finally gave me a reason to go in."),
    ("skill", "Part 2 · A skill you taught", 2,
     ["Describe a time you taught someone a skill. Say who it was, what you taught, how you demonstrated it and how you felt afterwards."],
     "Build a story around a failed attempt and a turning point. Use ‘until’ and ‘once’ to show progress.",
     "It wasn’t until I let my brother take the camera that I realised how confusing my instructions had been."),
    ("discussion-speaking", "Part 3 · Discussion and abstract questions", 5,
     ["Who should fund public learning spaces?", "Do online courses benefit all age groups equally?",
      "How might automation change what adults need to learn?", "Should employers give staff paid study time?"],
     "Move from a claim to a reason, a social example and an exception. Qualify broad claims with ‘tend to’ or ‘provided that’.",
     "Libraries tend to reach people who cannot afford private tuition, provided that opening hours suit shift workers."),
]

SAMPLES = {
    "line": [
        (5, """The graph shows bike hires in two stations. There are five years and there are many changes. Station A is 20 in 2020 and station B is 60 in 2020. This is a big difference and B is more high. In 2021 the number of A is 30 and the number of B is 55.

In 2022 A has 40 and B has 50. So the number for the first station is going up and the number for the other is going down. In the next year it is 60 for A and it is 45 for B. The people probably like the new bikes more because they are cheap.

In 2024 station A is 80. Station B is 40. There is a difference of 40 between the two numbers in the final year. At the beginning the difference was also 40. These are the changes in the two stations for the five years.""",
         "The values are accurate, but the year-by-year list obscures the reversal. ‘More high’ and the unsupported explanation weaken the report."),
        (8, """The line graph compares the numbers of bicycles hired per day at two stations between 2020 and 2024.

Overall, the stations exchanged positions over the five years. Daily rentals at A quadrupled, whereas those at B fell steadily by a third. Although the two series crossed between 2022 and 2023, the gap at the end of the period was exactly as wide as at the start.

In 2020, customers hired 60 bicycles a day at B, three times the figure for A. Over the following two years, rentals at A increased by ten each year to reach 40. Meanwhile, demand at B declined by five hires a year, narrowing the difference to just ten in 2022.

Growth at A then accelerated. The daily figure rose to 60 in 2023 and reached 80 a year later. By contrast, B maintained its earlier rate of decline, finishing at 40 hires per day, half the corresponding figure for A.""",
         "The overview identifies the reversal and equal gaps. Grouped figures support comparisons, with controlled tense and precise proportions."),
    ],
    "formal": [
        (5, """Dear Sir or Madam,

I am writing about my train that was cancelled. It was the train at eight on Monday from Vale to Brook. I was at the station early and I waited there for a long time. The man at the desk say there is no train. I was very unhappy about this because I wanted to arrive early.

I had to go to a meeting for my job. The meeting was important and I was late for the meeting. I got another ticket on a different train and I paid thirty pounds for this ticket. I did not want to spend this money and it was a very bad morning for me.

I want my money back. Please do something about this very soon. I have the ticket here at home and I can send the ticket to you if you need it. I hope you will write back to me.

Yours faithfully,
Sam Lee""",
         "The purpose is clear. Repetition, tense errors and a vague remedy limit precision."),
        (8, """Dear Sir or Madam,

I am writing to request reimbursement of an additional fare I incurred when your 08:00 service from Vale to Brook was cancelled on Monday 12 May. My original booking reference is VB614.

Although I arrived twenty minutes before departure, I only learnt of the cancellation when I approached the information desk at eight. The next service on which my ticket was valid would have arrived after midday. As I was due to lead a client meeting at ten, I had little choice but to purchase a ticket from another operator.

Even with this alternative arrangement, I missed the first half of the meeting and had to ask a colleague to deliver my presentation at short notice.

I would be grateful if you could refund the additional £30 to my original payment card. I have enclosed both tickets and the receipt for the replacement fare. Please let me know if you require any further documentation.

Yours faithfully,
Sam Lee""",
         "Booking details, consequences and a specific remedy develop all three points in a consistent formal register."),
    ],
    "opinion": [
        (5, """Some people say bus journeys should be free for everyone in the city. I agree with this idea because buses are very important for people. There are many people in cities and they have to travel every day. I think this idea is good for them and also good for the city.

Firstly, travelling by bus cost money and some people do not have much money. For example, a student needs to go to college every day and also needs to buy books and food. If the student does not pay for the bus he can buy more books. This is a good thing for students. Workers also have to pay for buses and this is expensive for workers too. Free buses can help all these people.

Secondly, there are many cars in cities and cars make pollution. If buses are free everybody will go by bus and there will be no traffic. This will be good for the environment. In my town there is a lot of traffic in the morning and it takes a long time to get to work. I think buses can help this problem a lot.

Some people think that the government has to pay a lot of money for free buses. This is true and it is a problem for the government. But I think it is a good idea because people like free things.

In conclusion, I agree buses should be free because they help people save money and they are good for cities. I hope in the future there will be more free buses.""",
         "A position is visible, but the prediction about all drivers is unsupported, the cost objection is dismissed and vocabulary repeats."),
        (8, """Removing bus fares would make an immediate difference to households on tight budgets. I support free travel for those households, but I disagree that cities should abolish fares for every passenger. Where transport budgets are limited, the frequency of a service matters as much as its price.

Consider a parent who takes two buses to work after dropping a child at school. Even a modest charge on each leg can absorb a sizeable share of the income from a short shift. A free travel pass could make accepting that shift worthwhile. Cities that already issue benefit cards could add travel entitlement to them, sparing applicants a second round of paperwork.

Extending the same entitlement to affluent commuters, however, would use money that could otherwise improve the network. A driver who needs to reach a hospital before a morning shift gains little from a free bus if the first one arrives at nine. Paying for an earlier departure could persuade that driver to leave the car at home. It would also give existing passengers access to jobs that were previously out of reach.

There is a reasonable argument for universal provision in places where collecting fares costs almost as much as the tickets bring in. A small town with a single circular route might save enough in administration to justify dispensing with tickets altogether. Large networks with substantial fare revenue face a different calculation.

Cities should therefore protect passengers who struggle to pay and use the remaining funds to fill gaps in service. A blanket policy would overlook the very different reasons people have for avoiding the bus.""",
         "The argument tests a qualified position against two concrete cases and a counterexample. Paragraphs progress logically and clauses express conditions accurately."),
    ],
    "interview": [
        (5, "I live near the water. It’s nice. There are many shops and I go there many times. I like it because it’s nice.", "Repetition replaces detail."),
        (7, "I live two streets back from the harbour. What I love is the little market that springs up on Fridays. I usually pop down before work for bread.", "Specific detail and natural phrasing extend the answer."),
    ],
    "place": [
        (5, "I went to the library last year. There was a workshop there. A lady helped me with my bike and I learned how to fix the wheel. It was very useful because I use my bike. I liked it very much.", "A clear sequence, but too brief for a sustained turn. Explain the repair."),
        (7, """There’s a little workshop behind our public library where you can borrow tools. I’d walked past it for years before a flat tyre finally gave me a reason to go in. This was last winter, just after I’d started cycling to work.

I expected someone to patch the tube for me. Instead, a volunteer called Jo handed me a bowl of water and asked me to find the hole. I felt a bit foolish until I saw a stream of tiny bubbles coming from the valve. I’d been looking in completely the wrong place.

What stayed with me was how little Jo actually said. She gave me enough time to work things out myself. A fortnight later my sister had the same problem and I knew exactly where to start. That was the first time I’d ever felt confident enough to teach someone a practical skill.""", "The incident carries the story, and the final example explains its importance."),
    ],
    "discussion-speaking": [
        (5, "The government should pay because people need these places. Some people have no money and they need to study. It is important.", "A reason is present but remains general."),
        (7, "I’d put the basic running costs on the public budget. Otherwise a library in a wealthy area could raise far more than one in a district where free study space is most needed. Businesses could still sponsor equipment, provided they didn’t control who could use it.", "Comparison and a condition develop a defensible policy."),
    ],
}
