"""Launch chapters. Node names and choice order are persistent save data."""
from .scene import Script

GOALS = {
    "daily": "Everyday life",
    "books": "Books and culture",
    "study": "Study or work",
    "personal": "A personal connection",
    "curious": "Just curious",
    "skip": "Decide later",
}
TICKED = {
    "daily": "I pictured myself ordering breakfast without pointing at anything.",
    "books": "I hadn't read a whole book in Mandarin yet. I wanted to, though.",
    "study": "That was what I'd be going there for, after all.",
    "personal": "There was a box for details. I left it empty.",
    "curious": "I felt a bit silly ticking that one, but it was true.",
    "skip": "I really didn't know. I could always come back to it.",
}
REASONS = {
    "daily": "I'd like to get through one whole day without my phone translating for me.",
    "books": "I want to read something in the original. Even if it takes me a month.",
    "study": "I'm scared I'll miss something important in class. And just… nod.",
    "personal": "There's someone I'd like to speak to. Properly.",
    "curious": "Honestly? I just wanted to see what it's like.",
    "skip": "I… don't know yet. Is that all right?",
}
REPLIES = {
    "daily": "A whole day! Okay. So what's first? You wake up, you're hungry…\nYue: Breakfast. We're starting with breakfast.",
    "books": "Oh! Oh, then I'll send you a poem. It's only four lines.\nYue: Don't worry, I made a glossary!",
    "study": "Everyone nods. I nodded for a whole semester once.\nYue: We'll start with how to ask them to go back one slide.",
    "personal": "Oh… that's a good reason.\nYue: Then we'll do hello first. You'll be nervous, so it should be one you don't have to think about.",
    "curious": "Good! Then you won't mind if I get sidetracked.\nYue: I get sidetracked a lot.",
    "skip": "Of course it is. I changed my mind three times before I picked literature.\nYue: We'll just start somewhere.",
}
HOMEWORK = {
    "daily": "how to order breakfast", "books": "a poem with four lines in it", "study": "one lecture slide",
    "personal": "the word hello", "curious": "a street sign she'd walked past", "skip": "an exercise that takes two minutes",
}


def script(key, state, run):
    visited = {node for node, _ in run["history"]}
    if key == "p01":
        return prologue(state.get("profile", {}).get("preferred", ""), visited)
    return arrival(state["cast"][1], state.get("question") == "lake", visited)


def prologue(preferred, visited):
    name = " ".join(preferred.translate(str.maketrans("{|}", "   ")).split())
    called = f", {name}" if name else ""
    goal = next((g for g in GOALS if g in visited), "skip")
    story = Script("application")
    add = story.add
    add("start", """
        I pressed Submit before I could talk myself into reading it through again.
        “Your application is in. We'll email you when a university confirms your placement.”
        People on the forum said to expect six weeks, though somebody there was still waiting after ten.""",
        card="Exchange year|Application received|Placement pending")
    add("goal", """
        There was one more page after that, marked optional.
        “What would you like to use your Mandarin for?”
        I'd spent the whole evening checking passport numbers. I didn't have an answer ready.""",
        [[label, g] for g, label in GOALS.items()], card="Before departure|Personal study plan")
    for g, label in GOALS.items():
        add(g, TICKED[g] + """
        There was nothing to do now except wait for the email. I thought I could at least get a few lessons in first.""",
            "browse", card=f"Study plan|{label}")

    story.scene = "profile"
    add("browse", """
        That's how I ended up on a tutoring site at eleven at night, watching people introduce themselves.
        They were all very good. They had nice lighting and clear voices, and they all finished with “book a trial lesson”.
        After the fourth one I couldn't have told you who was who.
        I decided to watch one more and go to bed.""", card="Online · Mandarin|Lin Yue|Trial lesson available", alone=True)
    add("intro", """
        Yue: Hello! My name is Lin Yue. I studied literature and for the past few…""", pose="welcome")
    add("crash", """
        There was a crash.
        She'd caught a cup with her elbow, and she only just grabbed it before it rolled off the desk.""",
        pose="surprise", cue="stamp")
    add("shout", """
        Grandma: {月！你又碰倒什么了？|Yuè! Nǐ yòu pèng dǎo shén me le?|YUE!! What did you knock over this time??}
        That was somebody else, shouting from downstairs. I actually jumped.""", pose="surprise")
    add("cup", """
        Yue: {就一个破杯子……|Jiù yí ge pò bēi zi…|Just a lousy cup...}""", pose="wry")
    add("fortune", """
        Grandma: {那杯子很贵的！你小心一点啊！|Nà bēi zi hěn guì de! Nǐ xiǎo xīn yì diǎn a!|You know, that cup cost me a fortune, be more careful with the things you knock over!}""",
        pose="concern")
    add("mark", """
        She turned the cup over and checked the mark on the bottom.
        After that she was a lot more careful with it.""", pose="think")
    add("five", """
        Yue: {好好好，我五分钟就下来。|Hǎo hǎo hǎo, wǒ wǔ fēn zhōng jiù xià lai.|Yeah, you're right, I'll be down in 5 minutes.}""")
    add("shoots", """
        Grandma: {四十分钟前你就这么说了！快下来！还得去买笋呢！|Sì shí fēn zhōng qián nǐ jiù zhè me shuō le! Kuài xià lai! Hái děi qù mǎi sǔn ne!|You told me that 40 minutes ago! Come down here right now!! Those bamboo shoots won't buy themselves!}
        I should probably have stopped watching. I really didn't want to.""", pose="wry")
    add("finish", """
        Yue: {知道啦，让我赶紧录完。|Zhī dào la, ràng wǒ gǎn jǐn lù wán.|Yeah, yeah. Let me finish this quickly}
        She fixed her hair and sat up straight again.""", pose="wry")
    add("again", "Yue: Hello! My name is…", pose="welcome")
    add("cut", """
        Grandma: YUE!!
        That was the end of the video.
        Did she know this was the one she'd put up?
        I didn't think she did.""", pose="surprise", cue="tap")
    add("book", """
        I watched it again. Then I covered the subtitles with my hand and watched it a third time.
        I caught “cup”, and maybe “forty”. The rest went straight past me.
        It was just two people talking at home, and I wanted to be able to understand that.""",
        [["Book a trial lesson", "call"]], card="Lin Yue|First lesson · Online")

    story.scene = "study"
    add("call", """
        It was the same desk, with the same cup on it.
        I'd been practising my hello since lunch. The second she appeared I forgot all of it.
        Yue: {听得见吗？|Tīng de jiàn ma?|Can you hear me?}""",
        [["听得见。 · Yes", "hello"], ["请再说一遍。 · Again, please", "slow"]], pose="welcome", cue="reveal")
    add("slow", """
        Yue: Ah, sorry, sorry. Too fast.
        Yue: {你好。|Nǐ hǎo.|Hello.}
        Okay. That one I knew.""", "hello", pose="explain")
    add("hello", """
        Yue: {我叫林月。|Wǒ jiào Lín Yuè.|I'm Lin Yue.}
        She waited. It took me a second to work out that it was my turn.""",
        [["你好，我叫… · Introduce yourself", "name"], ["你好，你是林老师吗？ · Are you Teacher Lin?", "teacher"]])
    add("name", f"""
        I got through the whole sentence without stopping.
        Yue: {{很高兴认识你！|Hěn gāo xìng rèn shi nǐ!|Nice to meet you!}}{' ' + name + '!' if name else ''}
        I was so pleased with myself that I nearly missed what she said next.""", "exchange", pose="welcome")
    add("teacher", """
        Yue: Yes! That's me. Well…
        Yue: Just Yue, please. Teacher Lin sounds so serious.""", "exchange", pose="welcome")
    add("exchange", """
        Me: I've applied for an exchange year. I don't know where yet.
        Yue: Oh, exciting! So why Mandarin?
        It was a normal question. I still had to think about it.""")
    add("reason", f"Me: {REASONS[goal]}")
    add("follow", f"Yue: {REPLIES[goal]}", pose="book")
    add("notes", """
        Yue: Right. I made slides. I have them right… no. That's a recipe.
        Yue: One second.
        She went quiet and clicked through a lot of folders.
        I'd been wondering the whole call if I should say something about the video.""",
        [["Tell her about the video", "tell"], ["Let her find the slides", "quiet"]], pose="think")
    add("tell", """
        Me: Um. Your introduction. Is it meant to have your grandmother in it?
        Yue: My what?""")
    add("which", "Yue: Was there… a cup in it?", pose="concern")
    add("yes", """
        Me: Yeah. She was worried about the cup.
        Yue: ……""")
    add("replace", """
        Yue: Oh no. Oh no, no, no. I picked the wrong one!
        Yue: They look the same in the little pictures! I've had it up since Tuesday!
        I told her it was the reason I'd booked.
        She had both hands over her face, so I don't know if she heard me.""", "deck", pose="surprise")
    add("quiet", """
        Yue: Found them! Sorry. I moved everything around so I'd be able to find it.
        I didn't say anything. She already seemed nervous enough.""", "deck", pose="book")
    add("deck", """
        Yue: Okay! Greetings. Here's a card, and you say hello to whatever is on it.""", pose="explain")
    add("horse", """
        Yue: {马|mǎ|Horse}. It goes down and then comes back up. Like you're not sure about it.
        There was a drawing of a horse on the card. For some reason it had eyebrows.""", card="Pronunciation|Third tone", pose="book")
    add("slip", """
        Me: {你好，妈！|Nǐ hǎo, mā!|Hi, Mum!}
        Yue: ……
        Me: ……What did I say?
        Yue: You said hi, Mum.""", card="Pronunciation|First tone", pose="surprise")
    add("pause", """
        She kept a straight face and clicked to the next slide.
        It was the same horse.
        She started laughing first, and then I couldn't stop either.""", pose="laugh")
    add("sorry", """
        Yue: Sorry! Sorry. I drew him myself. It's the eyebrows, isn't it?
        Yue: Okay. Once more. Down, and up.""", pose="laugh")
    add("redo", """
        Yue: {马。|Mǎ.|Horse.}
        I said it after her. Down, and up.
        Yue: There! That's a horse!
        After we hung up I booked four more lessons.""", pose="proud")

    story.scene = "evening"
    add("weeks", """
        After a few weeks the lessons were the thing I looked forward to most.
        She'd started propping the camera up on books, so I could finally see the top of her head.
        There was still no email. I'd stopped checking for it during lessons, at least.""")
    add("minutes", """
        Yue: Have you got five minutes? There's one more thing I want to show you.
        We were already out of time.""",
        [["Five of yours or five of mine?", "tease"], ["Sure, I’ve got time.", "clock"]], pose="book")
    add("tease", """
        Yue: Five of m… what's that supposed to mean?
        Me: Nothing.
        Yue: Set a timer! Go on. I'll prove it.""" if "quiet" in visited else """
        Yue: Five of m…
        Yue: You heard that part too.
        Me: I heard forty minutes.
        Yue: Then set a timer! Go on. I'll prove it.""", "clock", pose="tease")
    add("clock", """
        To explain it she had to tell me a story first, and the story was mostly about her cousin.
        Yue: …It's been twenty minutes, hasn't it?
        Me: Twenty-four.""", card="Lesson ended|21:24|Scheduled end · 21:00", pose="wry")
    add("homework", f"""
        We'd started sending voice notes as well.
        Six of them that week, all about {HOMEWORK[goal]}. Hers were longer than mine.""",
        "feedback" if "quiet" in visited else "newtake", cue="letter")
    add("feedback", """
        Yue: So. I watched my introduction.
        …Ah.
        Yue: You can hear her all the way down the stairs! And four people booked this week. Four!
        Yue: You knew! This whole time! …Should I take it down?""",
        [["Keep it. I booked because of it.", "keep"], ["Record a lesson instead.", "lesson"]], pose="surprise")
    add("keep", """
        Yue: Because of… really?
        Yue: Okay. Then it stays.
        Yue: I can't tell Grandma, though. She'll want to do another one.""", "cities", pose="laugh")
    add("lesson", """
        Yue: Mm. I could do the tones. With the horse.
        Yue: …Is the horse okay? You can be honest.""", "cities", pose="think")
    add("newtake", """
        Yue: The new introduction's up! Grandma wouldn't let me publish until she'd seen the whole thing.
        Me: What did she say?
        Yue: That the old one was better.""", "cities", pose="proud")
    add("cities", """
        Yue: Okay, last one, I promise. I've got two postcards. I say a city, you tell me where it goes.""", pose="book")
    add("first", """
        Yue: {北京|Běi jīng|Beijing}""", [["Beijing", "second"], ["Shanghai", "north"]], listening=True)
    add("north", """
        Yue: Almost! Listen to the front. {北|Běi|North}. The north one.
        Beijing, then. I moved the postcard.""", "second", pose="explain")
    add("second", """
        Yue: And… {上海|Shàng hǎi|Shanghai}""", [["Shanghai", "mail"], ["Beijing", "sea"]], listening=True)
    add("sea", """
        Yue: Listen to the end. {海|Hǎi|Sea}. Which one's by the sea?
        Shanghai. Right.""", "mail", pose="explain")

    story.scene = "application"
    add("mail", """
        It came on a Thursday, two minutes before my lesson.
        “Your placement has been confirmed. Please check the city below before accepting.”""",
        card="Exchange year|Accepted|Host city · 杭州", cue="letter")
    add("read", """
        I'd been waiting weeks for this, and now I was just staring at it.
        I could make out my name, the date and something about a deposit. The one thing I couldn't read was the city.
        Yue was already calling.""",
        [["杭州 · Show Yue the city", "share"], ["大学 · Show Yue the heading", "cityHint"]], card="Placement letter|大学   /   杭州")

    story.scene = "study"
    add("cityHint", """
        Yue: Oh, that's {大学|Dà xué|University}.
        Me: Which one, though?
        Yue: Go left. No, sorry, your other… the two next to it. Send me those.""", [["杭州", "share"]], pose="explain")
    add("share", """
        Me: Before we start. What are these two characters?
        I sent them over, and she leaned in to read.""", pose="read")
    add("wait", f"""
        Yue: Wait{called}, {{杭州？？|Háng zhōu??|Hangzhou??}} HAH, that's where I live right now!!!""", pose="surprise")
    add("excited", """
        Yue: Ohh, you gotta try out the noodles by campus, or, or the little boats on West Lake!
        Yue: While it's still warm!
        Yue: When do you get here? Did you book a flight? Don't book the night one, there's no bus!""", pose="laugh")
    add("breath", """
        Me: I found out where I'm going a minute ago.
        Yue: Oh.""")
    add("professional", """
        About five seconds went by.
        Yue: I apologize for my unprofessionalism.
        She said it very seriously, in the voice from her video.
        I was trying hard not to laugh.""",
        [["Laugh with her", "laugh"], ["So… where exactly are you?", "pan"]], pose="wry")
    add("laugh", """
        Yue: Don't laugh! I had a whole lesson planned!
        Yue: Forget it. Look, let me show you something. Hold on, the cable…""", "pan", pose="laugh")
    add("pan", """
        Yue: {我也在杭州。|Wǒ yě zài Háng zhōu.|I'm in Hangzhou too.}
        She'd more or less said so already, but I'd been too busy panicking to take it in.
        My teacher was going to be in the same city as me.""", pose="welcome")

    story.scene = "window"
    add("window", """
        The picture tipped sideways while she carried it over to the window, and then there were trees.
        So that was Hangzhou. I was really going.
        I wanted to ask her something before she turned the camera back round.""",
        [["西湖远吗？ · Is West Lake far?", "lake"], ["你喜欢吃什么？ · What do you like to eat?", "food"]])
    add("lake", """
        Yue: {不远。|Bù yuǎn.|It's close.}
        Yue: The first Saturday you're here, we'll go. I know a quiet side.""", "view")
    add("food", """
        Yue: {我喜欢吃面。|Wǒ xǐ huan chī miàn.|I like noodles.}
        Yue: There's a tiny place by campus. The first Saturday you're here, we'll go.""", "view")
    add("view", "Hangzhou, late summer. Leaves moving, traffic far off.", cue="reveal")
    return story.nodes


def arrival(volunteer, lake, visited):
    ning = volunteer == "Xu Ning"
    wait = "wait" in visited
    story = Script("airport", friend=volunteer)
    add = story.add
    add("start", """
        The blue suitcase came round again, the one with a pink bath sponge tied to the handle.
        Mine was plain black. Everyone had told me to tie something to it.
        I hadn't.""", card="杭州  ·  Hangzhou|Arrivals|Baggage claim   06")
    add("landed", """
        My phone found a signal and buzzed in my hand.
        Yue: {到了吗？|Dào le ma?|Have you arrived?}
        I wrote back that I was here, and still waiting for my bag.""", cue="letter")
    add("message", """
        Yue: I went down to the lake this morning! You know the path I told you about? It's open again.
        Yue: Wear bad shoes.""" if lake else """
        Yue: I checked. They still do the noodles with the little shrimp!
        Yue: They close at two. If I say “let's go after lunch”, tell me that's stupid.""")
    add("belt", """
        On its fourth lap a man came running up and grabbed the blue suitcase.
        Then the belt stopped, and there was nobody left but me.""")
    add("desk", """
        Clerk: Your bag missed the connection. It'll go to your residence office tomorrow.
        Me: Tomorrow?
        Clerk: In the morning.
        I said that was fine. It wasn't, really.""", card="Delayed baggage|Claim  0716|Delivery · Tomorrow")
    add("brush", "Clerk: Do you need a toothbrush?", [["Actually, yes.", "drawer"], ["I packed one.", "train"]])
    add("drawer", """
        She opened a drawer that was completely full of toothbrushes.
        That made me feel better, for some reason.""")

    story.scene = "metro"
    add("train", """
        The university had sent instructions. The first step was to find the subway, and there was a little picture of a train.
        That seemed doable, even with no sleep.
        There were two signs up ahead.""",
        [["地铁 · Subway", "ride"], ["出口 · Exit", "subway"]], card="Exchange pickup|地铁  →  大学站|University station")
    add("subway", """
        I followed everyone else up the stairs and came out in a car park.
        They all got into their cars.
        I went back down and looked for {地铁|Dì tiě|Subway}. It had the same little train on it.""")
    add("ride", """
        I got a seat. A little girl across from me was following the route map with her finger.
        Then we came up out of the tunnel, and there were apartment blocks right next to the line.
        A man on one of the balconies was trying to get a bedsheet in, and the wind kept taking it off him.
        The girl and I both turned round to see if he'd managed it, but we were already past.
        I'd been so nervous that I hadn't really looked at anything until then.""")
    add("station", """
        Then the speaker came on.
        Announcement: {下一站，大学站。|Xià yí zhàn, Dà xué Zhàn.|Next stop, University Station.}
        Which stop was that?""", [["University", "exit"], ["Airport", "stationHint"]],
        card="地铁|机场   →   大学站|Airport   ·   University", listening=True)
    add("stationHint", """
        No, I'd just come from the airport.
        I looked at the map again. {大学站|Dà xué Zhàn|University Station}. It was the next one.
        I got up way too early and went to stand by the doors.""")
    add("exit", """
        I showed the attendant my instructions, and he read the whole page.
        Attendant: {从右边的出口出去。|Cóng yòu bian de chū kǒu chū qu.|Go out by the exit on the right.}
        Which way was that?""", [["Right", "street"], ["Left", "right"]], listening=True)
    add("right", """
        I went left.
        Attendant: {右边。|Yòu bian.|On the right.}
        He pointed this time. He was nice about it.""")

    story.scene = "gate"
    add("street", """
        A bicycle bell rang behind me, and everybody stepped aside.
        It rang again. I was the only one still in the way.""")
    add("pdf", """
        I held the instructions up next to the gate. It was definitely the one in the picture, down to the dark patch on the wall.
        Somebody was supposed to meet me here.
        I looked around for a while. Nobody seemed to be looking for me.""", card="International office|East Gate  1|English edition · Last year")
    add("text", """
        My phone buzzed.
        Friend: {我在东门。|Wǒ zài dōng mén.|I'm at the east gate.}
        I checked the sign again. So was I.""", "bakery" if ning else "thumb", cue="letter")
    if ning:
        add("bakery", """
            Friend: Do you see the bakery? Go there! I'm right outside!""", [["The one with the red sign?", "three"]])
        add("three", """
            Friend: Yes! That one!
            Friend: Wait.
            Friend: There are three. They've all got red signs. Who does that?
            Friend: Okay, don't move. Can you open the last page of your instructions?""", "compare")
    else:
        add("thumb", """
            He sent me a photo of the sign on his gate. His thumb was over the number.""",
            [["Is that a one?", "circle"]], card="Photo attached|East Gate  ▰")
        add("circle", "Friend: Is what a one?", [["Send the photo back with his thumb circled", "two"]])
        add("two", """
            Friend: ……
            Friend: Oh. Sorry. It's a two.
            Friend: Can I see the directions they gave you?""", "compare")
    add("compare", """
        The university website had two sets of instructions, and mine were last year's.
        I was at East Gate 1. This year they were using East Gate 2.
        It was just round the corner.""",
        card="Pickup point|Last year  ·  East Gate 1|This year  ·  East Gate 2")
    add("gate", """
        Friend: I can run over! Or you come to me. Whichever. I can run.""" if ning else """
        Friend: I can come to you. Or you can come here.
        Friend: I don't mind. I'm just… standing here.""",
        [["请等一下。 · Wait for me here", "wait"], ["我自己找。 · I’ll find it", "find"]])

    story.scene = "printshop"
    add("wait", """
        There was a print shop next to the gate, so I waited there.
        The owner was taking down a big paper arrow that said NEW STUDENTS.
        I wanted to tell him there was still one left.""")
    add("left", """
        Friend: Okay, so if you're facing the gate, which side's the print shop on?""" if ning else """
        Friend: When you look at the gate… which side is the print shop?""",
        [["左边 · Left", "arrow"], ["右边 · Right", "leftHint"]], card="Your view|Print shop    ·    Gate 1")
    add("leftHint", """
        I'd been standing with my back to the gate.
        I turned round and looked again. {左边。|Zuǒ bian.|On the left.}
        I deleted my message and sent another one.""")
    add("arrow", """
        Print shop owner: Somebody coming for you? I can hold this up.
        That was kind of him, but it was pointing the wrong way.""", [["Could you turn it round?", "owner"]])
    add("owner", """
        Print shop owner: Hah! No wonder.
        He turned it round and held it over his head with both hands.
        Someone with a university lanyard came running round the corner, saw the arrow, and ran straight past me.""",
        "ring")

    story.scene = "passage"
    add("find", """
        I said I'd find it myself. I regretted that pretty quickly.
        Friend: {在自行车旁边往右走。|Zài zì xíng chē páng biān wǎng yòu zǒu.|Turn right by the bicycles.}
        There were bicycles everywhere.""", [["Turn right", "bell"], ["Turn left", "turnHint"]], listening=True)
    add("turnHint", """
        I ended up behind some bins.
        Friend: {往右走。|Wǎng yòu zǒu.|Turn right.} There's a roof. On your right.
        I turned round and saw it.""")
    add("bell", """
        It was a covered passage, with a brass bell hanging in the middle, so low that everyone on a bike had to duck.
        They did it without even looking up.
        I ducked as well, even though I was walking.""")
    add("pass", """
        I came out at the other gate.
        Someone with a university lanyard walked past me into the passage, staring at their phone.
        I thought about saying something, but it could've been anybody.""", "ring")

    story.scene = "printshop" if wait else "passage"
    add("ring", """
        My phone rang.
        Friend: Hello?
        I heard it in my ear, and then I heard it again from right behind me.""", cue="letter")
    if ning:
        add("meet", """
            Friend: Oh my god. I looked you right in the face!
            Friend: I thought, that's not them, they've got no luggage!
            Me: They lost it.
            Friend: They WHAT?""", pose="amused")
        add("photo", """
            Friend: Okay. Okay! We'll fix that. First, photo.
            Friend: Hold on. I want the writing in it, or nobody will believe me.""", pose="delighted")
    else:
        add("meet", """
            Friend: I'm getting an echo.
            Friend: ……
            Friend: Oh. Hi.
            Me: Hi.""", pose="amused")
        add("photo", """
            Friend: I'm supposed to take a picture. When you arrive. It's on the form.
            Friend: Can we do it there? You can see us both in the glass.""", pose="delighted")
    add("memory", """
        The owner was still holding up the arrow. I think he was enjoying himself.
        I hadn't slept for a day, and you can tell. I kept the picture anyway.""" if wait else """
        Behind us three people on bikes were ducking under the bell.
        I hadn't slept for a day, and you can tell. I kept the picture anyway.""", cue="stamp")

    story.scene = "walk"
    if ning:
        add("walk", """
            Friend: They told me I could do all my volunteer hours in one weekend.
            Friend: I thought I'd be sitting at a table!
            Friend: With a list! And a pen!""", [["How many more pickups?", "reason"]], pose="concerned")
        add("reason", """
            Friend: Today? One.
            Friend: I'm going to stand in the middle bakery and I'm not going to move.""", pose="amused")
    else:
        add("walk", """
            Friend: How long did they take? To answer. About your exchange.
            Me: Six weeks. Why?
            Friend: No reason.""", [["Are you applying too?", "reason"]], pose="concerned")
        add("reason", """
            Friend: ……
            Friend: It's open on my laptop. The form.
            Friend: Every time I go to close it, I think, well. I've already filled in my address.""", pose="amused")
    add("office", """
        On the way in she sent the new directions to the next person on her list, twice, to be safe.""" if ning else """
        On the way in he sent the exchange office a picture of my instructions, with “last year” circled, so it wouldn't happen to anybody else.""")

    story.scene = "room"
    add("key", """
        Friend: {这是你的钥匙。|Zhè shì nǐ de yào shi.|Here's your key.}
        Friend: Welcome to Hangzhou.
        I put it in my pocket, and then I kept checking that it was still there.""",
        pose="delighted", cue="reveal")
    add("lock", """
        Then I was on my own upstairs, in front of my own front door.
        I unlocked it, locked it and unlocked it again, just because I could.""", [["Open the door", "inside"]], alone=True)

    story.scene = "studio"
    add("inside", """
        There was a bed, a chair, and a desk with a lamp and a few books somebody had left behind.
        That was it. I'd be living here for a year.
        I'd been so excited on the way up the stairs.""", cue="stamp")
    add("echo", "Me: Oh.")
    add("home", "……oh, said the opposite wall.")
    return story.nodes
