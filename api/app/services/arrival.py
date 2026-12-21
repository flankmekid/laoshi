"""Launch chapters. Node names and choice order are persistent save data."""
GOALS = {
    "daily": ("Everyday life", "What’s the first thing you want to do on your own? Buy breakfast?"),
    "books": ("Books and culture", "I’ll send you a short poem. Four lines. I promise there’s a glossary."),
    "study": ("Study or work", "Let’s start with how to ask a lecturer to go back one slide."),
    "personal": ("A personal connection", "We can start with a greeting you’d actually use with someone you know."),
    "curious": ("Just curious", "Good. Then you won’t mind if we get a little sidetracked."),
    "skip": ("Decide later", "That’s fine. We can work it out as we go."),
}


def script(key, state, run):
    visited = {node for node, _ in run["history"]}
    nodes = {}

    def add(node, scene, who, en, dest=None, pose="listen", *, mandarin=None, card="", cue="", inline=None, listening=False):
        zh, py = mandarin or ("", "")
        choices = [["Continue", dest]] if isinstance(dest, str) else dest or []
        nodes[node] = dict(id=node, scene=scene, speaker=who, en=en, zh=zh, py=py, pose=pose,
                           choices=choices, card=card, cue=cue, listening=listening)
        if inline:
            # English surrounding the spoken phrase, plus its tap-to-read meaning.
            before, meaning, after = inline
            nodes[node]["inline"] = dict(before=before, meaning=meaning, after=after)

    if key == "p01":
        prologue(add, state.get("profile", {}), visited)
    else:
        arrival(add, state["cast"][1], state.get("question") == "lake", visited)
    return nodes


def prologue(add, profile, visited):
    name = profile.get("preferred")
    goal = next((g for g in GOALS if g in visited), "skip")
    add("start", "application", "Exchange office",
        "Your application is in. We’ll email you when a university confirms your placement.", "goal",
        card="Exchange year|Application received|Placement pending")
    add("goal", "application", "Study plan", "What would you like to use your Mandarin for?",
        [[label, g] for g, (label, _) in GOALS.items()], card="Before departure|Personal study plan")
    for g, (label, _) in GOALS.items():
        add(g, "application", "You", "I might as well get a few lessons in before the email comes.",
            "browse", card=f"Study plan|{label}")
    add("browse", "profile", "Tutor directory",
        "By the third video you can say “book a trial lesson” along with the teacher. In the fourth, someone leans so close to the camera you can count her eyelashes.", "intro", card="Online · Mandarin|Lin Yue|Trial lesson available")
    add("intro", "profile", "Yue", "Hello! My name is Lin Yue. I studied literature and for the past few…",
        "crash", "welcome")
    add("crash", "profile", "Recording", "A ceramic cup hits the desk and rolls toward the edge.",
        "shout", "surprise", cue="stamp")
    add("shout", "profile", "Grandma", "YUE!! What did you knock over this time??", "cup", "surprise",
        mandarin=("月！你又碰倒什么了？", "Yuè! Nǐ yòu pèng dǎo shén me le?"))
    add("cup", "profile", "Yue", "Just a lousy cup...", "fortune", "wry",
        mandarin=("就一个破杯子……", "Jiù yí ge pò bēi zi…"))
    add("fortune", "profile", "Grandma", "That cup cost me a fortune! Be careful with it!",
        "mark", "concern", mandarin=("那杯子很贵的！你小心一点啊！", "Nà bēi zi hěn guì de! Nǐ xiǎo xīn yì diǎn a!"))
    add("mark", "profile", "Recording", "She turns it over to check the little blue stamp underneath.", "five", "think")
    add("five", "profile", "Yue", "Yeah, you're right, I'll be down in 5 minutes.", "shoots", "listen",
        mandarin=("好好好，我五分钟就下来。", "Hǎo hǎo hǎo, wǒ wǔ fēn zhōng jiù xià lai."))
    add("shoots", "profile", "Grandma", "You told me that 40 minutes ago! Come down here right now!! Those bamboo shoots won't buy themselves!",
        "finish", "wry", mandarin=("四十分钟前你就这么说了！快下来！还得去买笋呢！",
                                   "Sì shí fēn zhōng qián nǐ jiù zhè me shuō le! Kuài xià lai! Hái děi qù mǎi sǔn ne!"))
    add("finish", "profile", "Yue", "Yeah, yeah. Let me finish this quickly", "again", "wry",
        mandarin=("知道啦，让我赶紧录完。", "Zhī dào la, ràng wǒ gǎn jǐn lù wán."))
    add("again", "profile", "Yue", "Hello! My name is…", "cut", "welcome")
    add("cut", "profile", "Grandma", "YUE!!", "book", "surprise", cue="tap")
    add("book", "profile", "You", "I want to understand what just happened without reading the subtitles.",
        [["Book a trial lesson", "call"]], card="Lin Yue|First lesson · Online")
    add("call", "study", "Yue", "Can you hear me?", [["听得见。 · Yes", "hello"], ["请再说一遍。 · Again, please", "slow"]],
        "welcome", mandarin=("听得见吗？", "Tīng de jiàn ma?"), cue="reveal")
    add("slow", "study", "Yue", "Hello. I’ll slow down.", "hello", "explain", mandarin=("你好。", "Nǐ hǎo."),
        inline=("", "Hello.", " I’ll slow down."))
    add("hello", "study", "Yue", "I’m Lin Yue.", [["你好，我叫… · Introduce yourself", "name"],
        ["你好，你是林老师吗？ · Are you Teacher Lin?", "teacher"]], mandarin=("我叫林月。", "Wǒ jiào Lín Yuè."))
    add("name", "study", "Yue", f"Nice to meet you{', ' + name if name else ''}!", "exchange", "welcome",
        mandarin=("很高兴认识你" + ("，" if name else "！"), "Hěn gāo xìng rèn shi nǐ"),
        inline=("", "Nice to meet you!", f" {name}!" if name else ""))
    add("teacher", "study", "Yue", "Yes! Yue’s fine, too.", "exchange", "welcome")
    add("exchange", "study", "You", "I’ve applied for an exchange. I don’t know where I’ll be studying yet.", "reason")
    reasons = dict(daily="I’d like to manage a whole day without my phone translating for me.",
                   books="I’d love to read something in the original, even if it takes me a while.",
                   study="I’m worried I’ll miss something important in class.",
                   personal="There’s someone I’d like to speak to in Mandarin.",
                   curious="Honestly? I just wanted to see what it was like.", skip="I’m still figuring out what to study first.")
    add("reason", "study", "You", reasons[goal], "follow")
    add("follow", "study", "Yue", GOALS[goal][1], "notes", "book")
    add("notes", "study", "Yue", "I’ve prepared a few slides for today. Just let me find the right file…",
        [["Tell her about the video", "tell"], ["Let her find the slides", "quiet"]], "think")
    add("tell", "study", "You", "By the way, was your introduction supposed to have the bit with your grandmother in it?", "which")
    add("which", "study", "Yue", "Was there a cup in it?", "yes", "concern")
    add("yes", "study", "You", "Yeah. She sounded pretty worried about it.", "replace")
    add("replace", "study", "Yue", "Oh no, I picked the wrong take. They look exactly the same in the little previews. Let me change it.", "deck", "surprise")
    add("quiet", "study", "Yue", "Found them! Sorry, I’ve been moving things around.", "deck", "book")
    add("deck", "study", "Yue", "Let’s try a greeting. You can say hello to anything on this card.", "horse", "explain")
    add("horse", "study", "Yue", "A horse. Let your voice dip on the last word.", "slip", "book",
        mandarin=("马", "mǎ"), card="Pronunciation|Third tone",
        inline=("", "Horse", ". Let your voice dip on the last word."))
    add("slip", "study", "You", "Hi, Mum!", "pause", "surprise", mandarin=("你好，妈！", "Nǐ hǎo, mā!"),
        card="Pronunciation|First tone")
    add("pause", "study", "First lesson", "Yue clicks ahead. The same horse fills the next slide and you both start laughing.", "sorry", "laugh")
    add("sorry", "study", "Yue", "Sorry! I drew him myself. It’s the eyebrows. Here, try that last sound again.",
        "redo", "laugh")
    add("redo", "study", "Yue", "Horse. Now you’ve got it.", "weeks", "proud", mandarin=("马。", "Mǎ."),
        inline=("", "Horse.", " Now you’ve got it."))
    add("weeks", "evening", "Two lessons later", "There's another book under the camera this week. For the first time you can see the top of Yue's head.", "minutes")
    add("minutes", "evening", "Yue", "Have you got five minutes? There’s one more thing I wanted to show you.",
        [["Five of yours or five of mine?", "tease"], ["Sure, I’ve got time.", "clock"]], "book")
    add("tease", "evening", "Yue", "Oh, you heard that part too. Set a timer, then.", "clock", "tease")
    add("clock", "evening", "Yue", "It’s been twenty minutes, hasn’t it?", "homework", "wry",
        card="Lesson ended|21:24|Scheduled end · 21:00")
    topics = dict(daily="a breakfast order", books="a four-line poem", study="a lecture slide",
                  personal="a greeting", curious="a street sign", skip="a short exercise")
    add("homework", "evening", "Messages", f"By the end of the week, you’ve traded six voice notes about {topics[goal]}.",
        "feedback" if "quiet" in visited else "newtake", cue="letter")
    add("feedback", "evening", "Yue", "I watched my introduction again. You can hear Grandma all the way down the stairs. Four people booked this week, though. Should I leave it up?", [["Keep it. I booked because of it.", "keep"],
        ["Record a lesson instead.", "lesson"]], "surprise")
    add("keep", "evening", "Yue", "I'll ask Grandma. She'll want to know how much I'm paying her.", "cities", "laugh")
    add("lesson", "evening", "Yue", "I could do the tones. I’d have to redraw the horse.", "cities", "think")
    add("newtake", "evening", "Yue", "New introduction’s up. Grandma watched it all the way through before I hit publish.", "cities", "proud")
    add("cities", "evening", "Yue", "Two postcards. Tell me where each one goes.", "first", "book")
    add("first", "evening", "Voice note · 1", "Which city did you hear?", [["Beijing", "second"], ["Shanghai", "north"]],
        mandarin=("北京", "Běi jīng"),
        listening=True)
    add("north", "evening", "Yue", "北 means north. This one’s Beijing.", "second", "explain",
        mandarin=("北京", "Běi jīng"),
        inline=("Listen for the first syllable in ", "Beijing", ". It means north."))
    add("second", "evening", "Voice note · 2", "And this one?", [["Shanghai", "mail"], ["Beijing", "sea"]],
        mandarin=("上海", "Shàng hǎi"),
        listening=True)
    add("sea", "evening", "Yue", "Listen for hǎi, the sea. Shanghai.", "mail", "explain",
        mandarin=("上海", "Shàng hǎi"),
        inline=("Listen for the second syllable in ", "Shanghai", ". It means sea."))
    add("mail", "application", "Exchange office", "Your placement has been confirmed. Please check the city below before accepting.",
        "read", card="Exchange year|Accepted|Host city · 杭州", cue="letter")
    add("read", "application", "You", "My lesson starts in two minutes. I can read the date, my name, even the bit about the deposit. Where am I going?",
        [["杭州 · Show Yue the city", "share"], ["大学 · Show Yue the heading", "cityHint"]], card="Placement letter|大学   /   杭州")
    add("cityHint", "study", "Yue", "That’s the word for university. What’s written beside it?",
        [["杭州", "share"]], "explain", mandarin=("大学", "Dà xué"),
        inline=("", "University", " means university. What’s written beside it?"))
    add("share", "study", "You", "Before we start, could you read these two characters for me?", "wait", "read")
    add("wait", "study", "Yue", "Wait" + (f", {name}" if name else "") + ", Hangzhou?? HAH, that's where I live right now!!!",
        "excited", "surprise", mandarin=("杭州？", "Háng zhōu?"),
        inline=("Wait" + (f", {name}" if name else "") + ", ", "Hangzhou?", " That’s where I live!"))
    add("excited", "study", "Yue", "Oh, you have to try the noodles by campus! And the little boats on West Lake, when it's still warm. When do you get here? Have you booked a flight?", "breath", "laugh")
    add("breath", "study", "You", "I was waiting to find out where I was going.", "professional", "listen")
    add("professional", "study", "Yue", "Right, of course. Sorry, I got a bit carried away.",
        [["Laugh with her", "laugh"], ["So… where exactly are you?", "pan"]], "wry")
    add("laugh", "study", "Yue", "I had a whole lesson planned. Look, let me show you something.", "pan", "laugh")
    add("pan", "study", "Yue", "I’m in Hangzhou too.", "window", "welcome",
        mandarin=("我也在杭州。", "Wǒ yě zài Háng zhōu."))
    add("window", "window", "Hangzhou", "The camera turns. A curtain catches on the corner of the screen.",
        [["西湖远吗？ · Is West Lake far?", "lake"], ["你喜欢吃什么？ · What do you like to eat?", "food"]])
    add("lake", "window", "Yue", "It’s close. Our first Saturday, I’ll take you along the quiet side.", "view",
        mandarin=("不远。", "Bù yuǎn."),
        inline=("", "It’s close.", " Our first Saturday, I’ll take you along the quiet side."))
    add("food", "window", "Yue", "Noodles. There’s a little shop by campus. Let’s go there on our first Saturday.", "view",
        mandarin=("我喜欢吃面。", "Wǒ xǐ huan chī miàn."),
        inline=("", "I like noodles.", " There’s a little shop by campus. Let’s go there on our first Saturday."))
    add("view", "window", "Window memory", "Hangzhou · Late summer", cue="reveal")


def arrival(add, volunteer, lake, visited):
    ning = volunteer == "Xu Ning"
    wait = "wait" in visited
    add("start", "airport", "Baggage claim", "A lone blue suitcase comes around again. Somebody tied a pink bath sponge to its handle.",
        "landed", card="杭州  ·  Hangzhou|Arrivals|Baggage claim   06")
    add("landed", "airport", "Yue · Voice note", "Have you arrived?", "message",
        mandarin=("到了吗？", "Dào le ma?"), cue="letter")
    add("message", "airport", "Yue · Voice note",
        "I went down to the lake this morning. The little path I told you about is open again. Wear shoes you can get dirty."
        if lake else "I checked. They still do the noodles with the little shrimp. They close at two, so if I say we’ll go after lunch, remind me how stupid that is.",
        "belt")
    add("belt", "airport", "Baggage claim", "On the fourth trip the owner of the blue suitcase comes running. The belt stops.", "desk")
    add("desk", "airport", "Clerk", "Your bag missed the connection. We’ll send it to the residence office tomorrow.",
        "brush", card="Delayed baggage|Claim  0716|Delivery · Tomorrow")
    add("brush", "airport", "Clerk", "Do you need a toothbrush?", [["Actually, yes.", "drawer"], ["I packed one.", "train"]])
    add("drawer", "airport", "Baggage desk", "She pulls open a drawer packed to the back with toothbrushes.", "train")
    add("train", "metro", "Airport station", "Your university sent instructions with a little picture of a train.",
        [["地铁 · Subway", "ride"], ["出口 · Exit", "subway"]], card="Exchange pickup|地铁  →  大学站|University station")
    add("subway", "metro", "Station guide", "出口 leads back outside. Follow 地铁 down to the train.", "ride",
        mandarin=("地铁", "Dì tiě"),
        inline=("That exit leads back outside. Follow ", "Subway", " down to the train."))
    add("ride", "metro", "On the train", "A child across the aisle follows the route on the map with a finger. When the train comes out into daylight you both turn to watch a man on a balcony wrestling a sheet in the wind.", "station")
    add("station", "metro", "Announcement", "Which stop is next?", [["University", "exit"], ["Airport", "stationHint"]],
        mandarin=("下一站，大学站。", "Xià yí zhàn, Dà xué Zhàn."), card="地铁|机场   →   大学站|Airport   ·   University",
        listening=True)
    add("stationHint", "metro", "Route map", "大学 means university. You’re one stop away.", "exit",
        mandarin=("大学站", "Dà xué Zhàn"),
        inline=("", "University Station", ". You’re one stop away."))
    add("exit", "metro", "Station attendant", "Which exit?", [["Right", "street"], ["Left", "right"]],
        mandarin=("从右边的出口出去。", "Cóng yòu bian de chū kǒu chū qu."),
        listening=True)
    add("right", "metro", "Station attendant", "This way. The one on your right.", "street", mandarin=("右边。", "Yòu bian."),
        inline=("This way. ", "On the right.", ""))
    add("street", "gate", "East Gate", "A bicycle bell rings twice behind you. You step aside just after everyone else does.", "pdf")
    add("pdf", "gate", "Pickup instructions", "The gate matches the photo down to the dark patch where a plaque used to hang. Nobody is waiting.",
        "text", card="International office|East Gate  1|English edition · Last year")
    add("text", "gate", volunteer, "I’m at the east gate.", "bakery" if ning else "thumb",
        mandarin=("我在东门。", "Wǒ zài dōng mén."), cue="letter")
    if ning:
        add("bakery", "gate", volunteer, "You see the bakery? Walk over there. I’m outside.",
            [["The one with the red sign?", "three"]])
        add("three", "gate", volunteer, "Oh. There are three. They’ve all got red signs. Can you open the last page of your instructions?", "compare")
    else:
        add("thumb", "gate", "Photo from Haoran", "His thumb covers the gate number in the photo.",
            [["Is that a one?", "circle"]], card="Photo attached|East Gate  ▰")
        add("circle", "gate", volunteer, "Where?", [["Send the photo back with his thumb circled", "two"]])
        add("two", "gate", volunteer, "Oh. Two. Sorry. Can I see the directions they gave you?", "compare")
    add("compare", "gate", "Exchange office", "Both files are still on the university website. The wall curves away between the two entrances.",
        "gate", card="Pickup point|Last year  ·  East Gate 1|This year  ·  East Gate 2")
    add("gate", "gate", volunteer, "I can come to One, or you can meet me at Two. Your call.",
        [["请等一下。 · Wait for me here", "wait"], ["我自己找。 · I’ll find it", "find"]])
    add("wait", "printshop", "East Gate 1", "The print shop owner is taking down a paper arrow marked NEW STUDENTS. "
        "On the back is the lunch menu from next door.", "left")
    add("left", "printshop", volunteer, "Which side is the print shop on as you face the gate?",
        [["左边 · Left", "arrow"], ["右边 · Right", "leftHint"]], card="Your view|Print shop    ·    Gate 1")
    add("leftHint", "printshop", "Street sign", "Face the gate. The copier is on your left.", "arrow",
        mandarin=("左边。", "Zuǒ bian."),
        inline=("Face the gate. The copier is on your ", "left", ""))
    add("arrow", "printshop", "Shop owner", "Want me to hold this up till your friend gets here?",
        [["Could you turn it round?", "owner"]])
    add("owner", "printshop", "East Gate 1", "He laughs, flips the menu around and raises the arrow. "
        "A student with a university lanyard walks right past you toward him.", "ring")
    add("find", "passage", volunteer, "Listen for the turn after the bicycle racks.",
        [["Turn right", "bell"], ["Turn left", "turnHint"]], mandarin=("在自行车旁边往右走。", "Zài zì xíng chē páng biān wǎng yòu zǒu."),
        listening=True)
    add("turnHint", "passage", volunteer, "Look for the roof on your right.", "bell", mandarin=("往右走。", "Wǎng yòu zǒu."),
        inline=("", "Turn right.", " Look for the roof on that side."))
    add("bell", "passage", "Bicycle passage", "A brass bell hangs so low that tall riders duck before they reach it.", "pass")
    add("pass", "passage", "East Gate 2", "Someone wearing a university lanyard walks right past you towards the passage. You turn to check the name on the badge, too late.", "ring")
    place = "printshop" if wait else "passage"
    add("ring", place, "Incoming call", "Your phone rings. You hear a hello by your shoulder and then the same voice in your ear.",
        "meet", cue="letter")
    add("meet", place, volunteer, "Oh my god, I looked you right in the face." if ning else "I’m getting an echo. Oh. Hi.",
        "photo", "amused")
    add("photo", place, volunteer, "Hold on. I want the writing in this." if ning else "Look at the reflection in the glass. There.",
        "memory", "delighted")
    add("memory", place, "Gate photograph", "The shop owner holds the arrow above his head." if wait else
        "A whole row of riders ducking under the same little bell.", "walk", cue="stamp")
    add("walk", "walk", volunteer, "They said I could get all my hours done in a weekend. I thought I’d be sitting at a table."
        if ning else "How long did it take them to get back to you about your exchange?",
        [["How many more pickups?" if ning else "Are you applying too?", "reason"]], "concerned")
    add("reason", "walk", volunteer, "Today? One. I’m going to go stand in the middle bakery."
        if ning else "I’ve got the application open on my laptop. Every time I go to close it I think, well, I’ve already filled out my address.",
        "office", "amused")
    add("office", "walk", "Residence office", "Ning sends the corrected directions to the next arrival." if ning else
        "Haoran sends a screenshot of the old instructions to the exchange office.", "key")
    add("key", "room", volunteer, "Here’s your key. Welcome to Hangzhou.", "lock", "delighted",
        mandarin=("这是你的钥匙。", "Zhè shì nǐ de yào shi."), cue="reveal",
        inline=("", "Here’s your key.", " Welcome to Hangzhou."))
    add("lock", "room", "Upstairs", "You turn the key back and forth a couple of times to get the feel of the lock.",
        [["Open the door", "inside"]])
    add("inside", "studio", "Your studio", "From the doorway you can see the bed, a chair and a desk with a lamp and a few books on it. Your voice carries in here.", "echo", cue="stamp")
    add("echo", "studio", "You", "Oh.", "home")
    add("home", "studio", "From the opposite wall", "…oh.")
