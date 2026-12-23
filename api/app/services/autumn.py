"""Autumn chapters. Node names and choice order are persistent save data."""


def four_bare_walls(story, at):
    add, check, ning = story.add, story.check, at.ning
    story.scene = "studio"
    add("start", """
        “Hello,” I said, just to check. The room really did echo.
        I should've gone to sleep. I'd been up since the morning before.
        Instead I went through the desk. There was a little key in the drawer, and it turned out to be for the drawer.
        I didn't own anything worth locking up, but I tried it.""")
    add("slip_1", """
        Then I gave the drawer a pull, to see if it would hold.
        The whole lock came off in my hand.""")
    add("slip_2", "Me: Oh.")
    add("slip_3", """
        ???: What?
        That came up through the floor. I didn't dare move.""")
    add("slip_4", """
        Friend: Hi! Me again! Can you send me a photo of your electricity meter?
        Friend: I was supposed to do it before I left. Sorry!""" if ning else """
        Friend: Sorry. Is my phone on your windowsill?
        I looked. It wasn't.""")
    add("slip_5", """
        Me: Which one's mine?""" if ning else """
        Me: What are you writing this on?""")
    add("slip_6", """
        Friend: No idea!
        Friend: Send me all of them.""" if ning else """
        Friend: ……
        Friend: Oh.
        Friend: It's been a long day. Sorry.""", pose="amused")
    add("slip_7", """
        The meter was behind the front door, next to a letter for whoever had lived here before me.
        I sent her the photo and put the letter on the shelf, in case they came back for it.""" if ning else """
        There was a letter by the front door, for whoever had lived here before me.
        I put it on the shelf, in case they came back for it.""")
    add("slip_8", """
        Then the residence office sent me a photo.
        It was a baggage slip, a bit blurry.""")
    add("slip_9", """
        Clerk: {这是你的吗？|Zhè shì nǐ de ma?|Is this yours?}""")
    add("slip_10", """
        My copy was in my jacket pocket, and the ink had smudged.
        The woman at the airport had read me the number, twice even, and I'd nodded without taking in any of it.""")
    check("bag", """
        Clerk: {尾号是零七一六吗？|Wěi hào shì líng qī yī liù ma?|Does the number end in 0716?}
        I held the slip up to the light.""", "Confirm 0716", "Confirm 0617", """
        No, wait. I went back and did it in pairs. {零七|Líng qī|07}. {一六|Yī liù|16}.""",
        card="Baggage claim|Claim 07 16|Delivery tomorrow · 8 am", reverse=True)
    add("bag_ok", """
        So they'd found it. I was so relieved I sat down on the floor.
        Then I remembered that my charger was in there too, and my phone was on nine percent.""")
    add("power_1", """
        Clerk: {明天八点下来吧。|Míng tiān bā diǎn xià lái ba.|Come down at eight tomorrow.}""")
    add("power_2", "Me: {早上吗？|Zǎo shang ma?|In the morning?}")
    add("power_3", "Clerk: {对，我买早饭之前。|Duì, wǒ mǎi zǎo fàn zhī qián.|Yes. Before I go out for breakfast.}")
    add("power_4", """
        So I probably shouldn't be late.
        I set an alarm for quarter to eight, and then I wondered if the phone would even last until then.""")
    add("battery", """
        I went through the desk again in case somebody had left a charger behind.
        They hadn't. Eight percent.""", [["Ask in the volunteer chat", "volts"], ["Check the residence handbook", "booklet"]])
    add("volts", """
        Me: Can I borrow a charger tonight? Mine's in my bag and my bag's not here""", "strip")
    add("booklet", """
        The handbook said every room had a power strip.
        I couldn't find one in mine, so I sent the page to the volunteer chat.""")
    add("strip", """
        Friend: Did you look under the desk? There was one under mine!
        Friend: I might have taken it with me. Don't tell them that.""" if ning else """
        Friend: I took a photo of a room in training. One second. I'll zoom in.
        Friend: ……
        Friend: There's one under the desk.""")
    add("dust", """
        I got down on the floor and looked.
        There was a clean patch in the dust where one used to be.""")
    add("downstairs_1", """
        Friend: Okay, go downstairs. There's a cupboard.
        Friend: He'll say it's locked. Ask him where the key is. He'll say there isn't one. There's a key!""" if ning else """
        Friend: The caretaker has one. He lent it to me.
        Friend: He'll ask for your room number. I told him the wrong one. He still brings it up.""", pose="concerned")
    add("downstairs_2", """
        I was too tired to trust myself with numbers, so I wrote my room number on my wrist.
        Then I got halfway down the corridor and had to go back for my key.""")
    story.scene = "office"
    add("downstairs_3", """
        The caretaker was up on a stool, changing the date on a wooden board to tomorrow's.
        I'd been practising one sentence all the way down the stairs, so I waited for him to finish.""")
    add("office", "Caretaker: You're the one from upstairs.")
    add("how", """
        I hadn't practised for that.
        Me: How… how did you know?""")
    add("echo", "Caretaker: I heard you say “oh”.")
    add("loan_1", "Me: Sorry. I'll keep it down.")
    add("loan_2", """
        Caretaker: That's nothing. The boy before you. First day, he brings a piano.""")
    add("loan_3", "Me: Up those stairs?")
    add("loan_4", """
        Caretaker: In pieces.
        Caretaker: What's that you've got?""")
    add("loan_5", """
        It was my cable. I held up my phone to show him the battery, and it died right there in front of him.""")
    check("borrow", """
        At least now I got to use my sentence.
        Me: {能借一下充电器吗？|Néng jiè yí xià chōng diàn qì ma?|Could I borrow a charger?}
        He opened a cupboard and held up two things.""",
        "Take the wall charger", "Take another cable", """
        I took the cable. I already had a cable.
        He held out the other one. {充电器|Chōng diàn qì|Charger}.""")
    add("borrow_ok", """
        Caretaker: That one I want back.
        Caretaker: The box too. No, take the box. It's in my way.""")
    add("settle_1", "Caretaker: {你住几号房？|Nǐ zhù jǐ hào fáng?|What's your room number?}")
    add("settle_2", """
        I showed him my wrist, and he copied the number into a notebook.""")
    add("settle_3", "Me: {什么时候还？|Shén me shí hou huán?|When should I bring it back?}")
    add("settle_4", """
        Caretaker: When your bag comes.
        Caretaker: If I'm not here, leave it by my cup.""")
    story.scene = "studio"
    add("settle_5", """
        I plugged my phone in and sat on the floor next to it.
        It took so long to come on that I started to think I'd broken that too.
        …There it was. One percent.
        Oh, thank god.""")
    add("settle_6", """
        The box still had somebody's address on it. I turned it upside down, and it made a pretty good table.""")
    add("unpack", """
        Somebody knocked, but by the time I'd got the door open they were gone.
        They'd left a welcome bag on the mat, with a box of hot rice in it.
        I hadn't eaten since the plane. I was starving.""",
        [["Call down the corridor", "thanks"], ["Leave a thank-you in the group chat", "type"]])
    add("thanks", "Me: {谢谢！|Xiè xie!|Thank you!}", "hall")
    add("hall", """
        ???: {不客气！|Bú kè qi!|You're welcome!}
        That came from downstairs. You really could hear everything in this building.""", "photo")
    add("type", """
        Three people answered with the same waving panda. I never found out which of them it was.""")
    add("photo", """
        There was a little packet of seasoning in the bag too, with a red boat on it. I shook it over the rice.
        The box was too low for the chair, so I'd have to eat somewhere else.""",
        [["Put it beside the bed", "bedside"], ["Eat by the window", "window"]])
    add("bedside", """
        I ate on the floor with my back against the bed. It was gone in about two minutes.
        Then I put my toothbrush and the wrapper on the box, next to the pillow, and took a picture for Yue.""", "label")
    add("label", "Yue: Is that… is your nightstand a parcel?", pose="tease")
    add("lamp_1", """
        Me: It's from the man downstairs. It's just the right height.
        I was a little proud of it, actually.""")
    add("lamp_2", "Yue: Okay, show me the rest! I want the whole tour.", pose="laugh")
    add("lamp_3", """
        I turned the phone a little to the left.
        Me: That's… pretty much it.""")
    add("lamp_4", """
        Yue: Can you turn the lamp off from the bed?
        Yue: That's the important thing.
        Yue: I had a room once where you couldn't.
        Yue: Try it. Go on. Lie down.""", pose="think")
    add("lamp_5", """
        I lay down and stretched. I could just about get the switch with two fingers.
        Then I sat up and hit my head on the desk.""")
    add("lamp_6", "Yue: What was that?", pose="concern")
    add("lamp_7", "Caretaker: I heard that too!", "lights")
    add("window", """
        I ate standing up at the window.
        Some people were playing badminton down in the courtyard, and they'd got the shuttlecock stuck in a tree.
        One of them threw a racket at it, and that got stuck too.
        I took a picture for Yue just as the second racket went up.""")
    add("tree", "Yue: I know that tree! Did they get them down?", pose="laugh")
    add("shuttle_1", "Me: They're talking about a third racket.")
    add("shuttle_2", "Yue: No! Tell them to wait. Call me. I want to see.", pose="wry")
    add("shuttle_3", """
        A girl in a red jersey was up on the bench, giving orders.
        The tallest one had found a broom.
        I held the phone sideways so Yue could see both of them.""")
    add("shuttle_4", "Yue: {往左一点！|Wǎng zuǒ yì diǎn!|A bit to the left!}", pose="explain")
    add("shuttle_5", "Me: They can't hear you.")
    add("shuttle_6", """
        Yue: But they can hear you! Open the window!
        I'd been here for half a day. I wasn't sure I wanted to start shouting at people.""", pose="tease")
    add("shuttle_7", """
        I opened it and shouted anyway.
        Everybody looked up at me. Then the one with the broom moved a bit to the left, and both rackets came down.
        They all cheered. So did Yue.""")
    add("lights", """
        Yue had another lesson after that, so we hung up.
        It got very quiet. I could hear somebody upstairs rolling a chair across the floor, and then back again.
        I was glad there was somebody up there.""")
    add("sleep", """
        I must have fallen asleep like that.
        I woke up seven minutes before the alarm, convinced I'd missed my flight.""")
    add("morning", "Clerk: {你的行李到了。|Nǐ de xíng li dào le.|Your luggage is here.}", cue="letter")
    story.scene = "office"
    add("case_1", """
        I was downstairs at two minutes to eight.
        The clerk was eating a steamed bun next to three suitcases, and all three of them were black.
        I really should've tied something to mine.""")
    add("case_2", "Clerk: {哪个是你的？|Nǎ ge shì nǐ de?|Which one's yours?}")
    check("identify", """
        Me: {黑色的，轮子坏了一个。|Hēi sè de, lún zi huài le yí ge.|The black one with a broken wheel.}
        That came out without me having to think about it.""",
        "Try the black one with three good wheels", "Take the black one nearest the door", """
        It rolled perfectly, so it couldn't be mine.
        Mine's {坏了|huài le|broken}.""")
    add("identify_ok", """
        It pulled hard to the left, the way it always did.
        I'd never been so happy to see that suitcase.""")
    add("case_3", """
        Clerk: I put tape on the sharp part. Mind your ankle.""")
    add("case_4", """
        Me: {谢谢，您慢慢吃。|Xiè xie, nín màn man chī.|Thank you. Enjoy your breakfast.}
        That got a smile.""")
    add("case_5", """
        The caretaker was on the phone, so I left the charger by his cup.
        I'd got the case halfway up the stairs when he called after me.""")
    add("case_6", "Caretaker: Keep the box!")
    story.scene = "studio"
    add("case_7", """
        Unpacking took about ten minutes. I'd packed in such a hurry that I'd forgotten what was in there.
        The room still looked pretty empty, but at least it had my things in it.""")
    add("case_8", """
        I pushed the case under the bed and kept the box as a table.""")
    add("end", """
        On Saturday morning Yue sent me a photo of her front door.
        There were five buzzers. She'd circled one of them, drawn two arrows to it and written “HERE!!”
        We'd been talking for weeks and I'd never met her in person. I left much too early.""")


def in_person(story, at):
    add, check, ning, lake = story.add, story.check, at.ning, at.lake
    story.scene = "study"
    add("start", """
        The right buzzer had tape over it that said KNOCK, so I went up and knocked.
        The door opened straight away, and a woman came out backwards.
        She was carrying one end of a huge framed photograph. I looked for whoever had the other end. There wasn't anybody.""")
    add("frame", """
        Xia: Oh, good. Could you get the bottom? Mind the glass.
        I got the bottom.
        Me: Got it.
        Xia: Thanks. You're Yue's student, aren't you?""")
    add("yes", "Me: Yeah. Hi. Um… where's this going?")
    add("another", """
        Xia: Just against the wall. There. Perfect.
        Xia: There's another one downstairs, could you…
        Xia: No, wait. Let me do this one first.""")
    add("door_1", """
        Xia: Can you tip it towards you? A bit more.
        Me: Like this?
        Xia: Yes. Stay there. I had a screw somewhere.""")
    add("door_2", """
        I'd found it. It rolled down the glass and dropped into my shoe.
        I couldn't let go of the frame, so I just stood there.""")
    add("door_3", "Yue: Xia! I said I'd come down and help!", pose="surprise")
    add("door_4", """
        Xia: You were teaching! It's fine, I've done two already.
        And there was Yue, at the end of the hall.
        She was shorter than I'd thought. I'd only ever seen her sitting down.""")
    add("door_5", "Me: Hi! Sorry, I can't… I think there's a screw in my shoe.")
    add("door_6", """
        Xia: Oh, that's mine! Sorry. Here, I'll take this end.
        Me: Thanks.
        Xia: No, thank you. I like this one, Yue.""")
    add("door_7", """
        I gave her the screw back and moved the frames over so Yue could get past.
        I'd practised “thank you for having me” the whole way here. It was a bit late for that now.""")
    add("pitch", """
        Yue: Sorry! Hi! You're here! Come in, come in. This is Lin Xia, we were at school together, she's not always…
        Yue: Xia, is one of those mine?""", pose="wry")
    add("print_1", "Xia: No. I gave you yours in June.")
    add("print_2", """
        Yue: You gave me the glass! I had to carry it home on the bus.
        Xia: Did I? Where's the picture, then?
        Yue: I don't know! You've got it!
        Xia: Huh.""", pose="tease")
    add("print_3", """
        Xia: Okay, you. Come and look at these. You're late for work, you're walking past.
        Xia: Which one do you stop for?""")
    add("framepick", """
        One was an empty street, around noon.
        In the other one somebody's hand was reaching out of a dark shop to straighten a price tag.
        I didn't know anything about photographs. She was really waiting for an answer, though.""",
        [["The street. I want to know where it goes.", "streetprint"], ["The hand. That tag will fall again.", "handprint"]])
    add("streetprint", """
        Xia: Ha! That's the big one. If the printer sticks to the price he gave me.
        Xia: Now look in the doorway. On the left. No, closer.""", "same")
    add("handprint", """
        Xia: Right? The man at the print shop keeps asking me where the rest of him is.
        Xia: Okay, now look at this.""")
    add("same", """
        She held the small one up next to the doorway in the big one.
        Me: Oh! It's the same shop.
        Xia: It's the same shop! Nobody ever sees it.
        Me: I didn't either. You had to show me.
        Xia: Well. Still.""")
    add("print_4", "Yue: How much wall are they giving you?", pose="think")
    add("print_5", """
        Xia: The bit by the toilets.
        Yue: Oh…
        Xia: No, it's good! Everybody has to go past it. I'm going to measure it now.""")
    add("flyer", """
        Xia: So there's this jazz bar. I can have it for one night, if I find somebody to play.
        Xia: Do you know anyone who takes pictures? Students, I mean. I want it to be mostly students.
        Me: Um. Maybe one person.
        Xia: Great. Send them this.""",
        card="Open call|Our street|Student photographs · Winter")
    add("reply", """
        I sent it to the only person I knew who took pictures.
        Friend: YES. How many signs does she want? I've got a whole street!
        Me: She wants to know how many.""" if ning else """
        I sent it to the only person I knew who took pictures.
        Friend: I have six of a crossing. It's the same crossing.
        Friend: They're at different times of day. Would she want all six?
        Me: He's asking if you'd want six of the same crossing.""")
    add("thread_1", "Xia: All of them! And full size, please. Everybody sends me tiny ones.")
    add("thread_2", "Friend: One of the shops is my aunt's. Is that cheating?" if ning
        else "Friend: Some of them are through a bus window. Is that okay?")
    add("thread_3", "Xia: Did you take them yourself?")
    add("thread_4", "Friend: {是我拍的。|Shì wǒ pāi de.|I took them.}")
    add("thread_5", """
        Xia: Then it's fine. Are you free on Thursday? I need somebody to hold the tape measure.
        I was just passing messages back and forth at this point, so I made them a group chat.""")
    add("thread_6", """
        Xia: Right. I'm off. Nice to meet you!
        Me: You too. Do you need a hand with…
        She'd already gone. She caught the buzzer with the corner of the frame on her way past, and it buzzed.""")
    add("thread_7", "Yue: Oh. It works again.", pose="wry", alone=True)
    add("desk", """
        Then it was quiet, and we sat down.
        I'd had seven lessons with her by now, and I had no idea what to do with my hands.
        Yue was looking for something in her notebook. I think she was nervous too.""")
    add("mic", "Yue: Okay. So. Can you hear me?", pose="surprise")
    add("joke", """
        Me: …Yes?
        Yue: Oh my god. I always say that.
        Me: I can hear you fine.
        Yue: Good. Good!""")
    add("chair", """
        Yue: No, wait, come round to this side. You'll be reading it upside down.
        Yue: I did practise this. I sat in your chair and everything.
        Me: I don't know which one's my chair.
        Yue: That one. …No, this one.""", pose="laugh")
    add("lesson_1", """
        From her side I could see the books she used to put under the camera, and the cup.
        It was all much smaller than it looked on my screen.""")
    add("lesson_2", "Me: What's behind that door? I always thought it was another room.")
    add("lesson_3", """
        Yue: That? It's a cupboard.
        Me: Oh.
        Yue: Did you think I had a big flat?
        Me: A bit, yeah.""", pose="laugh")
    add("lesson_4", """
        She opened it to show me. There was a mop in there, and an ironing board.
        And the horse. She'd glued him onto a piece of cardboard.""")
    add("lesson_5", "Me: You kept him!")
    add("lesson_6", """
        Yue: I have to! There's a boy on Tuesdays who won't start until he's said hello to him.
        Me: Does he get it right?
        Yue: Every time.
        Me: …Okay.
        Yue: He's six! They're good at tones when they're six.""", pose="proud")
    add("lesson_7", """
        Yue: So! Today we're doing time. I'm hungry, and I've got another student at two.
        Me: That's not part of the lesson.
        Yue: It is now.""", pose="explain")
    check("morning", """
        Yue: {我们十点上课，上一小时。|Wǒ men shí diǎn shàng kè, shàng yì xiǎo shí.|We start at ten and study for an hour.}""",
        "Finish at eleven", "Finish at ten", """
        That was when we started.
        She held up one finger. {一小时|Yì xiǎo shí|One hour}. I counted forward from ten.""", reverse=True)
    add("morning_ok", "Me: So we finish at eleven. How long does it take to get there?")
    add("lesson_8", """
        Yue: {去二十分钟，回来也要二十分钟。|Qù èr shí fēn zhōng, huí lái yě yào èr shí fēn zhōng.|Twenty minutes there, and twenty minutes back.}""")
    add("lesson_9", "Me: Is that with looking for your keys?")
    add("lesson_10", """
        Yue: They're on the hook. I put them there this morning.
        Me: Okay.
        Yue: They are!""", pose="tease")
    add("lesson_11", """
        She looked over at the hook to make sure.
        Then she wrote “+10” on the calendar anyway.""")
    check("clock", """
        Yue: {下午两点我有课。|Xià wǔ liǎng diǎn wǒ yǒu kè.|I have a lesson at two this afternoon.}
        Yue: So when should we go?""", "Go out at eleven", "Go out at two", """
        Yue: No, that's when I have to be back here! {下午|Xià wǔ|Afternoon}. {两点|Liǎng diǎn|Two o'clock}.
        Me: Ah. Sorry. Right.""", card="Saturday|10:00 · Our lesson|14:00 · Next student", reverse=True)
    add("clock_ok", """
        Her phone buzzed. Somebody wanted an extra lesson.
        On her calendar there was a block on Saturday evening that said WRITING. She moved it to Sunday to make room.
        There was already one on Sunday, so now there were two.
        Me: What are you writing?
        Yue: Hm? Oh, nothing. Homework. Shall we go?""")
    if lake:
        story.scene = "lake"
        add("outing", """
            So we went to the lake.
            I'd been wondering what I'd say about it. It was big, and a bit grey, and I liked it.
            Me: It's nice.
            Yue: Isn't it? It's better when you can see the other side.
            Then she grabbed my sleeve.
            A man was crouching at the edge with an enormous camera, pointing it out at the water. There was a heron standing right behind him.""")
        add("tell", "Yue: Do we tell him?", pose="tease")
        add("heron_1", "Me: I think we have to. How do you say “heron”?")
        add("heron_2", """
            Yue: {白鹭|Bái lù|White heron}. No, wait, don't shout it! You'll scare it.
            Me: So what do I say?
            Yue: I don't know! Just tell him it's behind him.""", pose="think")
        add("heron_3", "The heron took one step to the side. The man still hadn't noticed.")
        add("heron_4", """
            Me: Okay. Okay, I can say that.
            I'd never talked to a stranger here without practising it first.""")
        check("help", "Me: {在您后面！|Zài nín hòu miàn!|It's behind you!}", "Point behind him", "Point across the lake", """
            He looked at the lake, because that was where I was pointing.
            {后面|Hòu miàn|Behind}. I turned round and pointed the other way.""")
        add("help_ok", """
            He turned round and started taking pictures straight away.
            I looked over at Yue. She was holding her phone up in the air.
            Me: You're missing it!
            Yue: Sh. Listen. Somebody's playing the saxophone.
            It was coming from across the water. She was recording it. She told me later that she does that a lot.""")
        add("bench_1", """
            The man came over to show us his screen. The heron had a fish in its beak.
            Me: Oh, wow. I didn't even see the fish.
            Yue: Me neither!""")
        add("bench_2", "Photographer: {要一张吗？|Yào yì zhāng ma?|Would you like a copy?}")
        add("bench_3", """
            Me: {好，谢谢您。|Hǎo, xiè xie nín.|Yes, thank you.}
            He typed in my number and went back to look for the heron.""")
        add("bench_4", """
            We found a bench.
            Yue: You asked me about this, do you remember? If it was far.""", pose="welcome")
        add("bench_5", """
            Me: You said you could see it from your window.
            Yue: No I didn't.
            Me: You moved the camera and said “there”. It was a tree.""")
        add("bench_6", """
            Yue: In winter you can! When the leaves come down there's a gap, and you can see… well. You can see some grey.
            Me: I'd like to see that.
            Yue: It's really not very good.""", pose="wry")
        add("bench_7", "The saxophone was still going. Whoever it was kept trying the same high note and missing it.")
        add("bench_8", "Me: Shouldn't we go? You've got a student.")
        add("bench_9", """
            Yue: Let's wait till he gets it.
            Me: He might not get it.
            Yue: He will.""")
        add("bench_10", """
            It took him four more tries.
            Yue stood up and clapped, so I did too. I don't think he could hear us from there.
            Yue: Okay. Now we're late.""")
    else:
        story.scene = "shop"
        add("outing", """
            So we went for noodles.
            Me: Is this the place? With the shrimp?
            Yue: This is the place!
            The owner knew her. She wanted to know how Grandma was, and Yue had just filled her mouth.
            Owner: Swallow first.
            Yue nodded and pointed at me with her chopsticks.
            Me: Oh, I haven't met her. I've only… heard her.
            Owner: Ha! I bet you have.""")
        check("help", "Owner: {一人一半。|Yì rén yí bàn.|Half each.}", "Split the sides", "Give Yue both", """
            I pushed both plates over to Yue. It seemed polite.
            The owner pushed one of them back. {一半|Yí bàn|Half}.""")
        add("help_ok", """
            It was really good. I didn't say anything for a while.
            Yue had put her phone down next to the stove. I thought she'd forgotten it.
            Me: Your phone's getting wet.
            Yue: It's recording. I like how it sounds in here.
            Through the serving hatch I could see tables, and a teapot. There was a whole other shop back there.""")
        add("shortcut", """
            Yue: That's the teahouse.
            Me: So you can just walk through.
            Yue: Yes! I went all the way round the block for a year. Nobody told me.""", pose="wry")
        add("saucer_1", "Owner: Your grandmother comes through every Thursday.")
        add("saucer_2", "Yue: What? She sends me round the outside! With all the towels!", pose="surprise")
        add("saucer_3", "Owner: She says you stop to eat.")
        add("saucer_4", """
            Yue: I don't always stop to eat.
            Owner: Mm.
            Yue: …More tea?""")
        add("saucer_5", "Yue: Have some peanuts. Is it okay? Why are you looking at your bowl like that?", pose="tease")
        add("saucer_6", "Me: No, it's great. You drew this for me once. In our second lesson.")
        add("saucer_7", "Yue: Did I? Oh! And you said, what a nice boat.", pose="laugh")
        add("saucer_8", "Me: It had an oar!")
        add("saucer_9", """
            Yue: That was the spoon!
            Me: Oh. …That makes more sense.""", pose="wry")
        add("saucer_10", """
            She borrowed a pen and drew it again on the back of the receipt.
            This time she put a little man in the bowl, rowing.
            Yue: There. Now you're right.
            Me: I'm keeping that.
            Yue: It's the receipt! Okay. Yes.""")
    add("play", """
        We listened to the recording on the way back.
        Yue: {开始录了吗？|Kāi shǐ lù le ma?|Is it recording?}
        That was the first thing on it.""")
    add("cut", "Yue: Oh no. Can you cut that bit off?", pose="concern")
    add("most", """
        Me: You talk on the next bit too.
        Yue: And after that?
        Me: That's me.
        Yue: Hm.""")
    add("late_1", "Yue: It's still nice. …What time is it?", pose="think")
    add("late_2", "Me: Twenty past one. We've got forty minutes.")
    add("late_3", "Yue: Oh, good. Where are my keys?", pose="surprise")
    add("late_4", "Me: You're holding them.")
    add("late_5", "Yue: Ah. Thanks.", pose="wry")
    add("late_6", """
        I was nearly home when she sent me next week's homework.
        It was a photo of the page on her desk. She'd got the hook in the picture as well, with the keys on it.
        Me: Well done.""", alone=True)
    add("end", """
        Then there was one from Xia.
        Xia: Can you two bring the posters to the teahouse next week? I might have found somebody to play!
        I said yes, and then I looked up how to say “poster”.""")


def two_bowls(story, at):
    add, check, tong, lake, visited = story.add, story.check, at.tong, at.lake, at.visited
    story.scene = "teahouse"
    add("start", """
        I dropped the poster tube on my way in, and it rolled right across the teahouse.
        Me: Sorry! Sorry.
        Nobody had noticed. Yue was holding a wooden rail against the wall with both arms, and the owner was squinting at a spirit level.""")
    add("railtest_1", "Owner: Your end's low.")
    add("railtest_2", """
        Yue: It's on the mark!
        Owner: It's low.
        Yue: You made the mark!""", pose="concern")
    add("railtest_3", "Owner: Then the mark's low.")
    add("railtest_4", "He rubbed it out and drew another one. There were already five or six up there.")
    add("railtest_5", "Me: Hi. I can get Xia, if you need her.")
    add("railtest_6", """
        Yue: Oh, hi! No, she's on the phone to the printer. Don't go in there.
        Yue: Can you put the posters down somewhere dry?
        Me: It's all a bit wet.
        Yue: On the chair, then.""", pose="wry")
    add("railtest_7", """
        A tape measure shot out past my foot.
        ???: Sorry!
        Me: It's okay.
        There was somebody lying under the windowsill.""")
    add("order", """
        Yue: Have you eaten? Could you go and get us some lunch? I can't let go of this.
        Me: Sure. What do you want?
        Yue: Anything. Whatever you're having. Oh, wait, no.""", pose="think")
    add("onion", "Yue: {不要葱，谢谢。|Bú yào cōng, xiè xie.|No spring onion, please.}", pose="explain")
    add("count_1", "Me: No onion. For both of us?")
    add("count_2", """
        Yue: No, no, you have it! It's just me. I'm teaching pronunciation after this.
        Yue: Last week I did a whole hour with a bit of it in my teeth.
        Me: Oh no.""", pose="think")
    add("count_3", "Me: Somebody should've told you.")
    add("count_4", """
        Yue: One of the little ones did! At the end.
        Yue: Can you pass me that pencil? By the chair. Just kick it over.""", pose="wry")
    add("count_5", """
        I kicked it under the table, so I had to go and get it.
        Whoever had been under the windowsill was coming out at the same time, with a sketchbook.""")
    add("intro", f"""
        Yue: Oh, you haven't met! This is {at.musician}. From architecture.
        Me: Hi.
        Musician: Hi.
        Yue: Xia wants a recording for the show, so we're looking for somewhere quiet.""")
    add("noise", """
        Musician: It isn't here.
        Me: It seems pretty quiet.
        Musician: There's the fridge.
        I listened. She was right, there was a fridge.""" if tong else """
        Musician: Can you say something? From over there.
        Me: Um. What should I say?
        Musician: That's fine. Did you hear that buzzing, under your voice?
        Me: No?
        Musician: It's the fridge.""")
    add("measure_1", "Me: Maybe they could unplug it for a bit.")
    add("measure_2", """
        Musician: I asked. It's full of fish.
        Me: Ah.""")
    if tong:
        add("margin", """
            She showed me the sketchbook. It was the room we were in, drawn from the other side.
            Me: Wow. That's really good.
            Musician: The fridge is wrong. I can't get the fridge.""")
        add("verse", """
            There was writing all over the drawing. A line of it went up the side of the door and along the top.
            Me: Is this a song?
            Musician: ……Yes. Sorry. I ran out of paper.""")
        add("margin_reply", "Me: No, I like it. It goes all the way round!")
        add("margin_answer", """
            Musician: The chorus is on the next page.
            She turned over to check, and then she shut the book.
            Musician: It's not finished.""")
    else:
        add("margin", "Musician: Can you do it again from the door? Just count to three.")
        add("verse", "Me: {一，二，三。|Yī, èr, sān.|One, two, three.}")
        add("margin_reply", """
            He played it back for me. I sounded very serious.
            There was a loud clunk in the middle of it, right over the three.
            Me: What was that?""")
        add("margin_answer", """
            Musician: The fridge again. It does that every forty-six seconds.
            Me: That's okay, if it's a short song.
            Musician: It's three minutes.
            Me: Oh.""")
    add("measure_3", "Me: We could try outside. There's the courtyard.")
    add("measure_4", """
        Musician: There's a man out there with a drill.
        Me: Maybe he's finished.""")
    story.scene = "courtyard"
    add("measure_5", """
        We went out to look. He hadn't finished.
        But then he put the drill down, sat on the step and opened a lunch box.""")
    add("measure_6", """
        Musician: ……How long do you think he takes for lunch?
        Me: I don't know. Half an hour?
        Musician: Okay. Okay, I'll get my things.""")
    story.scene = "shop"
    add("lunch", """
        That reminded me that I was supposed to be getting lunch too.
        The noodle shop was full. The owner recognised me from Saturday, which made me happier than it should have.""" if not lake else """
        That reminded me that I was supposed to be getting lunch too.
        Yue had told me about a shortcut through the courtyard. The noodle shop at the end of it was full, and I ended up squeezed in next to the counter.""")
    add("here", "Owner: {在这儿吃吗？|Zài zhèr chī ma?|Eating here?}")
    add("counter_1", "Me: {打包，谢谢。|Dǎ bāo, xiè xie.|To go, please.}")
    add("counter_2", "Owner: {几碗？|Jǐ wǎn?|How many bowls?}")
    add("number", """
        I held up two fingers, but she was looking at the pot.
        I had to actually say it.""",
        [["两碗 · Two bowls", "two"], ["两位 · Two people", "people"]])
    add("people", """
        Owner: Two people? You're sitting down?
        Me: No, no. Sorry. To go.""", "two")
    add("two", "Me: {两碗。|Liǎng wǎn.|Two bowls.}")
    add("counter_3", "Owner: {两碗都要葱吗？|Liǎng wǎn dōu yào cōng ma?|Spring onion in both?}")
    add("garnish", """
        Right. The onion. That was the one thing Yue had asked me to get right.
        Did I even want any?""",
        [["Some on mine", "green"], ["Neither of us needs it", "plain"]])
    add("green", "Me: {这碗要。|Zhè wǎn yào.|Just in this one.}", "bowls")
    add("plain", "Me: {两碗都不要，谢谢。|Liǎng wǎn dōu bú yào, xiè xie.|None in either, thank you.}", "two_plain")
    add("two_plain", """
        Owner: Tell him, he's doing the lids!
        The cook behind her already had the spoon in the onions.""", "plain_order")
    check("plain_order", "Me: {两碗都不要葱！|Liǎng wǎn dōu bú yào cōng!|No spring onion in either bowl!}",
          "Check both bowls", "Only check mine", """
        He showed me one of the bowls and waited.
        {都|Dōu|Both}. Oh, right. I had to look at the other one as well.""")
    add("plain_order_ok", """
        Cook: No onion. No onion. Okay?
        Me: Okay. Thank you!""", "bowls_ok")
    check("bowls", """
        Me: {打包，两碗，一碗不要葱。|Dǎ bāo, liǎng wǎn, yì wǎn bú yào cōng.|Two bowls to go, one without spring onion.}
        That was the longest thing I'd ever ordered.
        Then he put the lids on, and I couldn't tell which one was which.""",
        "Mark the plain lid for Yue", "Mark the green lid for Yue", """
        Cook: No, no.
        {不要葱|Bú yào cōng|No spring onion}. He tapped the other lid.""", reverse=True)
    story.scene = "courtyard"
    add("bowls_ok", f"""
        The bag broke when I was about halfway back.
        I got the bowls onto a wall before anything spilled. Now I had two very hot bowls and no bag.
        {at.musician} was out here, under the arch, trying out the recorder. The man with the drill was still eating.""",
        [["Ask for a hand with lunch", "carry"], ["Offer to hold the recorder", "record"]])
    add("carry", """
        Me: Sorry, could you help me with these? My bag broke.
        Musician: Sure. I'll take the… ow. Is the other one any better?
        Me: No.
        Musician: Okay. Slowly, then.
        We walked very slowly.
        Musician: Are you coming to the show? Could you sit at the back? I never know if people can hear the words.""")
    add("hand_1", "Me: Sure. How do I tell you?")
    add("hand_2", "Musician: Put your hand up, maybe. If you can't hear me.")
    add("hand_3", "Me: You might not be able to see me.")
    add("hand_4", """
        Musician: Oh. I don't know. It'll be dark.
        Musician: Can we try it?""")
    add("hand_5", """
        I put my bowl down, went to the far end of the wall and put my hand up.
        A delivery driver stopped and asked me if I'd ordered dumplings.
        Me: No, sorry! I'm just… no.""")
    add("hand_6", """
        Musician: Maybe not your hand.
        Musician: You need something bigger. Hold still a second.
        She drew an onion on my lid with a thick black pen. It took her a while. She did the roots and everything.
        Musician: Hold that up.""" if tong else """
        Musician: Maybe not your hand.
        Me: Yeah.
        He took the receipt off the other bowl and folded it over.
        Musician: Wave this, with the white side out. I'll look for that.""")
    if tong and "plain" in visited:
        add("crossed", """
            Me: There isn't any onion in this one, though. There isn't any in either of them.
            Musician: Oh.
            She thought about it, and then she got out a ruler and crossed the onion out.
            Musician: There.""")
    add("pocket", "I said I'd bring it to the show. I washed the lid that evening and put it in my bag." if tong
        else "I said I'd bring it to the show. I put it in my wallet so that I wouldn't throw it away.", "rail")
    add("record", """
        Me: I can hold that for you. I've got to wait for these to cool down anyway.
        Musician: Oh, thanks. Can you stand closer to the arch? A bit more. There.
        Musician: You can put your lunch in the crate.
        Musician: Okay. Don't move.""")
    add("arch_1", """
        I held the recorder up and tried not to breathe too loudly.
        It was just one verse. I didn't catch all the words, but I liked it.
        Then a scooter turned in at the far end. I thought that was that, but the man saw the recorder and turned his engine off.""")
    add("arch_2", """
        Musician: Can you go left? Where the bricks change colour.
        Me: Here?
        Musician: Yes. It's a different wall. It sounds different.""" if tong else """
        Musician: Stay exactly there. I'm going to draw round your shoe.
        Me: Why?
        Musician: So we can find it again.""")
    add("arch_3", """
        We did another verse from there. The last word came back off the far wall a tiny bit late.
        Behind it you could hear the man pushing his scooter past us, trying to be quiet.""")
    add("arch_4", "Me: Sorry, you can hear him walking. We could do it again.")
    add("arch_5", """
        Musician: No, I like that one.
        Me: Really?
        Musician: Mm. Keep it.""")
    story.scene = "teahouse"
    add("rail", """
        When we got back the rail was up.
        Me: It's straight!
        Yue: Don't look at it too long.
        She took a picture of the lids, so she'd know what to ask for next time.""", alone=True)
    add("lunchbreak_1", "Yue: Oh, they're still hot! Thank you. Was it busy?", pose="welcome")
    add("lunchbreak_2", "Me: Really busy. I needed some help.")
    add("lunchbreak_3", "Yue: With the ordering?", pose="tease")
    add("lunchbreak_4", "Me: No, I did the ordering. The bag broke.")
    add("lunchbreak_5", """
        Yue: Wait, you did all of it? The onion and everything?
        Me: Yeah.
        Yue: By yourself!
        Yue: Sit down, sit down. Eat it before it goes cold.""", pose="proud")
    add("lunchbreak_6", """
        The owner cleared a corner of the table for us. He asked where I was from, and what I paid for my room, and he thought it was too much.
        Me: Is it?
        Yue: He says that to everybody.""")
    add("caller", """
        Then Yue's phone rang. She held it away from her ear, so I could hear it too.
        Grandma: {你们在吃饭吗？|Nǐ men zài chī fàn ma?|Are you two eating?}""")
    add("lunchbreak_7", """
        Yue: Yes. Yes, I brought the towels. No, the clean ones.
        Yue: Thursday? What happened to Friday?
        Yue: …Okay. Okay! I'll ask.""")
    add("end", """
        Yue: Grandma's card game is on Thursday now, and she needs somebody to help at the stall.
        Yue: Do you want to come? You don't have to.
        Me: No, I'd like to. Does she know I'm coming?
        Yue: She's the one who asked.
        I'd only ever heard her shouting.
        Me: What should I bring?
        Yue: Nothing! Just come.""", pose="welcome")


def tea_stall(story, at, key, state, run, gift):
    add, check = story.add, story.check
    story.scene = "stall"
    if key == "a05":
        add("start", """
            I'd ironed a shirt for this.
            There was a woman at the card table already, looking at her watch. She had a piece of chalk, and she was giving herself a point for every minute.""")
        add("chalk_1", "Auntie Fang: You're eight minutes late.")
        add("chalk_2", "Grandma: {你昨天也迟到了。|Nǐ zuó tiān yě chí dào le.|You were late yesterday.}")
        add("chalk_3", "Auntie Fang: We didn't play yesterday.")
        add("chalk_4", "Grandma: {就是啊。|Jiù shì a.|Exactly.}")
        add("chalk_5", """
            So that was Grandma. She was tiny. From the voice, I'd been expecting somebody much bigger.
            She wiped the eight points off the board with her sleeve and sat down.
            Auntie Fang: Hey!""")
        add("chalk_6", "Yue: That's Auntie Fang. If she asks, we were here before two.", pose="tease")
        add("chalk_7", "Me: Were we?")
        add("chalk_8", """
            Yue: Nearly. Can you hold these for a second?
            Me: Sure.""", pose="wry")
        add("chalk_9", """
            It was a big pile of towels. She'd wrapped something up in the middle of them, and I could see the handle sticking out.
            It was the cup. The one from the video.
            Grandma had seen it too.""")
        add("cup", "Grandma: {你怎么把那个杯子带来了？|Nǐ zěn me bǎ nà ge bēi zi dài lái le?|Why did you bring THAT cup?}")
        add("own", "Yue: You said to bring my own cup!", pose="surprise")
        add("bag", "Grandma: {快放回包里！|Kuài fàng huí bāo lǐ!|Put it back in the bag!}")
        met = {
            "tell": "This is the student who told me I'd put the wrong video up.",
            "quiet": "This is the one who knew about the video and didn't tell me. For weeks.",
        }
        add("intro", f"""
            Yue: Grandma. {met.get(state.get("disclosure"), "This is my student, from the computer. The one with the horse.")}
            Me: Hello. It's… nice to meet you.
            Grandma looked me up and down. I was glad about the shirt.""", pose="wry")
        add("hear", "Grandma: {能听见我在楼下说话吗？|Néng tīng jiàn wǒ zài lóu xià shuō huà ma?|Could you hear me, down there?}")
        add("clear", "Me: {听得很清楚。|Tīng de hěn qīng chu.|Very clearly.}")
        add("voice_1", """
            Grandma: {你听见什么了？|Nǐ tīng jiàn shén me le?|What did you hear?}
            The card table had gone quiet. They all wanted to know.""")
        add("memory", "Yue was shaking her head at me.",
            [["Mention the bamboo shoots", "bamboo"], ["Imitate the shout", "imitate"]])
        add("bamboo", "Me: {您说要买笋。|Nín shuō yào mǎi sǔn.|You said you had to buy bamboo shoots.}", "shoots")
        add("imitate", """
            I don't know why I did it.
            Me: {月！！|Yuè!!|YUE!!}""")
        add("answering", """
            Yue: What?
            Yue: ……
            Yue: That was you? I thought that was… oh, that's horrible. Don't ever do that again.
            Me: Sorry.
            Grandma was laughing so much that she had to put her cards down.""", pose="surprise")
        add("shoots", "Grandma: {去晚了，好的都卖完了。|Qù wǎn le, hǎo de dōu mài wán le.|We went too late. The good ones were gone.}")
        add("voice_2", "Yue: You said you liked the little ones!", pose="concern")
        add("voice_3", "Grandma: {我那是客气。|Wǒ nà shì kè qi.|I was being polite.}")
        add("voice_4", """
            Yue: That was in August! You could have said!
            Grandma waved a hand at her and went back to her cards.
            Yue: …She never told me that. Come on, help me with the tray.
            We dried it together. It was a relief to have something to do.""")
        add("empty", """
            There were three of them playing, and a place laid for a fourth, with a chipped cup turned upside down.
            I thought it had been left like that by mistake, so I turned it the right way up.
            Grandma turned it back.
            Me: Oh, sorry.""")
        add("waitcup_1", "Me: Is it broken?")
        add("waitcup_2", "Yue: No, feel underneath. There.", pose="think")
        add("waitcup_3", """
            The chip was only on the bottom. You could drink out of it perfectly well.
            Me: So why's it upside down?
            Yue: Because she's not here yet.""")
        add("waitcup_4", "Auntie Fang: {她来吗？|Tā lái ma?|Is she coming?}")
        add("waitcup_5", "Grandma: {她去接她老伴了。|Tā qù jiē tā lǎo bàn le.|She's gone to fetch her husband.}")
        add("waitcup_6", "Auntie Fang: He knows where we are.")
        add("waitcup_7", """
            Grandma: They changed his bus. Last week he missed the stop.
            Auntie Fang: Oh.
            Auntie Fang: …Did he get home all right?
            Grandma: He got home.""")
        add("waitcup_8", """
            The water was ready, so I brought the pot over. I thought I might as well do all the cups.
            I picked up the chipped one, and Grandma put her hand on the tray.""")
        check("pour", "Grandma: {等一下。|Děng yí xià.|Wait a moment.}", "Leave it upside down", "Pour now", """
            I'd already started pouring. She got her own cup under it just in time.
            Me: Sorry! Sorry.
            {等|Děng|Wait}, she said again. She didn't seem angry.""", reverse=True)
        add("pour_ok", """
            Yue: That's for when she gets back. She likes it really hot.
            Me: Okay. So I just leave it?
            Yue: Just leave it. She'll turn it over herself.""", pose="tease")
        add("return", """
            She came back a few minutes later, holding a tall old man by the sleeve.
            She sat down, turned her cup over and gave it to me to fill.""")
        add("game_1", "Fourth player: {这是刚泡的吗？|Zhè shì gāng pào de ma?|Is this fresh?}")
        add("game_2", "Grandma: {你看着我倒的。|Nǐ kàn zhe wǒ dào de.|You watched me pour it.}")
        add("game_3", "Fourth player: Not mine. His.")
        add("game_4", """
            His was from the old pot. Grandma swapped it for hers without saying anything.
            I don't think he noticed. Yue had, though. She saw me looking.""")
        add("game_5", "Me: So they do this every week.")
        add("game_6", """
            Yue: Every Thursday. And Friday, if somebody's losing.
            Me: Who's losing?
            Yue: Don't ask that.""")
        add("game_7", """
            Auntie Fang dealt the cards. There were five hands.
            Me: I thought there were four of you.
            Auntie Fang: Hm?
            She took one of them back.""")
        add("game_8", "Grandma: {给我十分钟。|Gěi wǒ shí fēn zhōng.|Give me ten minutes.}")
        add("game_9", """
            Yue: That's going to be an hour.
            Yue: I'll look after the stall. Can you stay for a bit? If you've got homework, it's fine.
            I did have homework.
            Me: No, I can stay.""", pose="tease")
    else:
        done = [job for job in ("tea", "plants", "meal") if job in run["visits"]]
        add("start", """
            Grandma pushed the chalk over to me before I'd even sat down.
            Somebody had added a zero to her score.
            Me: That wasn't there last week.
            She pointed at Auntie Fang. Auntie Fang pointed at her.""",
            card="Visits|Tea · Plants · Supper|Done · " + (", ".join(done) or "none yet"))
    add("job", """
        Grandma: {能帮我一下吗？|Néng bāng wǒ yí xià ma?|Can you give me a hand?}
        Me: Of course. What should I do?""",
        [["Serve tea", "tea"], ["Tend the plants", "plants"], ["Stay for supper", "meal"], ["Watch the game", "watch"]])
    check("tea", """
        The big pot was a lot heavier than it looked.
        Grandma: {再来一杯。|Zài lái yì bēi.|One more cup.}""", "Fill the upright cup", "Turn the chipped one over", """
        I reached for the chipped one, and all four of them said “ah”.
        Me: Right. Sorry. Not that one.""")
    add("tea_ok", """
        She took a sip and went back to her cards.
        Me: Was it okay?
        Yue: She drank it, didn't she?""")
    add("steep_1", "Grandma: {太烫了，等一会。|Tài tàng le, děng yí huì.|Too hot. Wait a bit.}")
    add("steep_2", """
        So I waited for a bit and then went round again.
        This time I got to the fourth player just as she turned her cup over.
        Fourth player: Oh, that's quick! Thank you, dear.""")
    add("steep_3", "Fourth player: Will you have this one tomorrow?")
    add("steep_4", "Me: Um, I'd have to check. I've got a class until three…")
    add("steep_5", """
        Fourth player: ……The tea, I mean. I want to buy some.
        Me: Oh! Sorry. I'll ask.
        Fourth player: No, no. You go to your class.""", "done")
    check("plants", """
        There was a row of plants along the back, and each pot had a chopstick stuck in it.
        Grandma: {这盆不用浇水。|Zhè pén bú yòng jiāo shuǐ.|This one doesn't need water.}""",
        "Water the dry pot", "Water the damp one", """
        She caught the watering can before I could start.
        {不用|Bú yòng|No need}. She pulled the chopstick out to show me. It was wet all the way up.""", reverse=True)
    add("plants_ok", """
        When I'd finished she broke a piece off one of them and pushed it into an empty pot.
        She asked me how to write my name, and I wrote it on a label for her.
        Me: Is that for me?""")
    add("leaves_1", "Me: I'd love to take it home.")
    add("leaves_2", "Grandma: {等它长根。|Děng tā zhǎng gēn.|When it has roots.}")
    add("leaves_3", """
        The pot next to mine had a label too, an old one, and I could only just read it. It said Yue.
        Me: Is this yours?""")
    add("leaves_4", """
        Yue: Oh, that. I've had that since I was eleven.
        Me: But it's still here.
        Yue: I ask her every spring. She always says, in a month.
        Me: …Right.""", "done", pose="wry")
    check("meal", """
        There was a lot of supper. I'd thought I was staying for a snack.
        Grandma: {给她留一点。|Gěi tā liú yì diǎn.|Save her some.}
        One of the players was still over at the counter, arguing about her change.""", "Set a portion aside", "Finish the plate", """
        I already had the last piece in my chopsticks.
        {留|Liú|Keep some back}. I put it back.""")
    add("meal_ok", """
        Then everybody else put something on that plate too.
        When she finally sat down, she had more than any of us.""")
    add("extra_1", "Fourth player: {这是给谁的？|Zhè shì gěi shéi de?|Who's this for?}")
    add("extra_2", "Me: {给您的。|Gěi nín de.|For you.}")
    add("extra_3", """
        Fourth player: All of this? I can't eat all of this.
        She cut it in half and put half of it on my plate.
        Me: Oh, no, I've already…
        Fourth player: Eat, eat.
        I ate it. I gave a bit to her husband when she wasn't looking.""", "done")
    add("watch", """
        Grandma patted the stool next to her, so I sat down.
        She tipped her cards so that I could see them, and put a finger to her lips.
        I nodded. I didn't know the rules, so there wasn't much I could give away.""")
    check("winner", """
        Yue: {谁先到十分谁就赢。|Shéi xiān dào shí fēn shéi jiù yíng.|First to ten points wins.}
        Me: So who should I be watching?
        Yue: Look at the board.""", "Watch Auntie Fang", "Watch Grandma", """
        I looked at Grandma. She had six. Auntie Fang had nine.
        {十分|Shí fēn|Ten points}. So Fang only needed one more.""",
        card="Chalkboard|Fang 9 · Grandma 6|Next hand · 1 point")
    add("winner_ok", """
        Auntie Fang put her cards down one at a time.
        Auntie Fang: There. Ten.
        Grandma: Let me count them.
        She counted them twice. Then she put the chalk in her pocket.
        Auntie Fang: Where are you going with that?""")
    add("done", """
        Afterwards I did the washing-up, and I put the chipped cup back upside down, the way it had been.
        Grandma saw that. She patted the seat next to her.
        I think I'd done something right.""")
    add("chalkphoto_1", """
        I took a picture of the scoreboard before I left.
        Right after that Grandma wiped it clean.""")
    add("chalkphoto_2", "Grandma: {发给我。|Fā gěi wǒ.|Send me that.}")
    add("chalkphoto_3", "Me: The score? But… you just wiped it off.")
    add("chalkphoto_4", "Grandma: {擦之前拍的。她欠我两分。|Cā zhī qián pāi de. Tā qiàn wǒ liǎng fēn.|You took it before I wiped it. She owes me two points.}")
    add("chalkphoto_5", """
        She took the phone out of my hand to type her number in.
        It asked for a profile picture, so she took one of the kettle.
        Yue: Did you just give her your number?
        Me: She gave me hers.
        Yue: Oh no.""")
    gift()
    if key == "a05":
        add("end", """
            When I got home there was chalk all over my good shirt.
            Xia: Photo walk tomorrow! Has anyone got an umbrella?
            Me: I didn't know it was going to rain!
            Xia: I don't know if it is! It might!""")
    else:
        add("end", """
            I took another picture of the score before I went.
            Grandma waited until I'd finished, and then she wiped it off.
            Me: See you next week.
            Grandma: Bring a bag. You can take some oranges.""")


def rain_check(story, at):
    add, check, ning, tong, lake, visited = story.add, story.check, at.ning, at.tong, at.lake, at.visited
    story.scene = "rain"
    add("start", ("""
        I'd been on this path before, with Yue. The heron had been just over there.
        There was no sign of it today.""" if lake else """
        So this was West Lake. I'd been here since September and I still hadn't seen it.
        I couldn't really see it now, either. It was too misty.""") + """
        Xia had given us one of the prints to carry, in a folder. She'd said it was very simple.
        Then a raindrop landed right on the white edge.""")
    add("drops_1", """
        Friend: Umbrella! Hold the umbrella!
        Me: I am!
        Friend: Not over me, over the picture! The ink's running!""" if ning else """
        Friend: I've got plastic sleeves. From orientation.
        Me: Oh, great.
        Friend: Can you hold the folder flat? I have quite a lot of them.""")
    add("drops_2", """
        She unzipped her coat and put the whole folder up her jumper. One of the corners was sticking into her chin.
        Me: That can't be comfortable.
        Friend: It's fine. Don't make me laugh.""" if ning else """
        The small sleeves were too small. The big ones were too small as well, but not by as much.
        He put one on from each end, and there was still a bare strip across the middle.
        Friend: ……Hm.""")
    add("drops_3", "Me: How far is it to the bar?")
    add("drops_4", """
        Friend: Two stops. But the bus only comes every half an hour.
        Me: Oh no.""", pose="concerned")
    add("drops_5", """
        My phone rang.
        Xia: I'm outside! There are two side doors, and the man with the keys is at the other one!
        Me: We're on our way. It's raining a bit.
        Xia: How's my print?""")
    add("status", "I looked. There was a thin blue line in the margin that hadn't been there a minute ago.",
        [["Send a close-up", "damage"], ["Ask how much margin she needs", "margin"]])
    add("damage", """
        Xia: Oh, that's fine, I can cut that off. Just don't let it get to the building.
        Me: Okay.
        It was very close to the building.""", "dry")
    add("margin", """
        Xia: About a finger. Why?
        Me: No reason.
        Xia: Why?""")
    add("dry", """
        Me: It's a tiny bit blue at the edge. We're getting it under a roof now.
        Xia: Okay. Okay. Run, please.""")
    add("drops_6", """
        There was a shed for the gardeners a bit further along. A man was just putting his cart away, and he moved over so that we could fit in too.
        Me: Thank you!
        The roof was tin. Once the rain really got going, we had to shout.""")
    if ning:
        add("reason", """
            Friend: My hours went through yesterday! Did I tell you? I'm done!
            Me: What? Congratulations!
            Friend: Thanks! I could've stayed in bed today!""", pose="concerned")
        add("ask", "Me: So why didn't you?")
        add("why", """
            Friend: Well… do you see that sign? Over there. They're painting over it.
            Friend: There are only two characters left. I wanted to get them before they're gone.
            Me: You came out in this for a sign?
            Friend: It's a good sign.""")
        add("oldsign", """
            Friend: I saw him paint it. The first time, I mean. I was six.
            Friend: He kept leaving his glasses at the bottom. So he'd do a bit, and climb all the way down, and put them on, and look at it, and go back up again.""")
        add("saw", "Me: I can't believe you watched all of that.")
        add("kid", """
            Friend: All afternoon. I was on the counter in my aunt's shop. She'd given me a bag of sunflower seeds.
            Friend: I made a mess, I think. I remember getting told off.""")
        add("crop", """
            Friend: You see the extra dot, there? He told me there was a nail he had to cover up.
            Me: That's clever.
            Friend: My aunt says he sneezed.""")
    else:
        add("reason", "Friend: So. I sent it.", pose="concerned")
        add("ask", """
            Me: Sent what?
            Friend: The application.
            Me: Oh! When?""")
        add("why", """
            Friend: Ten minutes ago. At the bus stop.
            Friend: Could you hold my phone? I keep checking if it went.
            I had a look. It had gone.
            Me: It says sent.
            Friend: Okay. Good.
            Friend: It definitely says sent.""")
        add("apply", """
            Me: It definitely says sent.
            Friend: There was a question on it. “Describe a time you helped someone in a new place.”""")
        add("helped", """
            Me: Did you write about me?
            Friend: Sorry. I should've asked.
            Me: No, no. Did you put in the thumb?""")
        add("honest", """
            Friend: All of it. The thumb, the wrong gate.
            Friend: My mother said to take it out. She thinks it makes me look disorganized.""")
        add("kept", """
            Me: Oh no. I like the thumb.
            Friend: I left it in.
            Friend: ……
            Friend: I keep thinking about getting off the plane. And there's just nobody there. And I don't know where anything is.
            I wanted to tell him that it would be fine, but I didn't actually know that.
            Me: It was like that for me too. For a bit.
            Friend: What did you do?
            Me: I don't know. I ate a lot of noodles.
            Friend: …Okay.""")
    add("lens_1", """
        Friend: We need a copy shop. They'll have a proper cover for it. Can you ask somebody? I can't move.""" if ning else """
        Friend: We need a copy shop. They'd have a bigger sleeve. Can you ask somebody? I'll hold both ends.""")
    add("wet", """
        I'd have rung Yue, but she was teaching.
        Me: Okay. I'll be right back.
        I went out into the rain to look for somebody who wasn't in too much of a hurry.""")
    add("where", "Me: {请问，复印店在哪儿？|Qǐng wèn, fù yìn diàn zài nǎr?|Excuse me, where's the copy shop?}")
    check("turn", "Passerby: {过马路，往左走。|Guò mǎ lù, wǎng zuǒ zǒu.|Cross the road and go left.}",
          "Cross and turn left", "Stay on this side", """
        I thanked her and set off, and she called me back.
        Passerby: No, no! {过马路|Guò mǎ lù|Cross the road}. You have to go over there first.""", reverse=True)
    add("turn_ok", "Passerby: {就在车站旁边。|Jiù zài chē zhàn páng biān.|It's right by the bus stop.}")
    add("rideBefore_2", "Me: {谢谢，在左边，对吗？|Xiè xie, zài zuǒ bian, duì ma?|Thank you. On the left, right?}")
    add("rideBefore_3", """
        Passerby: On the left, yes. Wait. My left?
        She turned round to check.
        Passerby: No, it's the left.""")
    add("rideBefore_4", """
        In the end she just walked me to the crossing and pointed at it.
        Me: Thank you! Sorry. Thank you.
        Passerby: You need an umbrella!""")
    story.scene = "copyshop"
    add("rideBefore_5", """
        The man in the copy shop took the print out very carefully and laid it on the counter.
        There was a little blue patch where the sky met the roof, so it had got to the building after all.
        Me: Is it bad?
        He shrugged. I'd have to tell Xia.""")
    add("rideBefore_6", "Owner: {多大的？|Duō dà de?|What size?}")
    add("rideBefore_7", """
        I had no idea how you said the size. I pointed at the print.
        Me: {能装下这张就行。|Néng zhuāng xià zhè zhāng jiù xíng.|Anything this one fits in.}""")
    add("rideBefore_8", "Owner: This one, then. And take these, for the corners.")
    add("rideBefore_9", """
        He ended up doing the corners himself, and then he only charged us for the sleeve.
        Me: You forgot the corners.
        Owner: It's nothing. Go on, before it starts again.""")
    story.scene = "rain"
    add("rideBefore_bus", """
        So the print was safe, more or less. I hadn't realised how worried I'd been.
        """ + ("""Across the road a man was going up a ladder with a pot of white paint.
        Friend: Oh no. He's starting.""" if ning
               else """The rain had nearly stopped, and there was some light coming through over the lake.
        Friend: That's nice.""") + """
        And then the bus came round the corner, five minutes early.""",
        [["Double back for the picture", "picture"], ["Catch the bus", "bus"]])
    add("picture", """
        Me: Go on, go and get your picture! There'll be another bus.
        Friend: Really? Okay! Come on!
        We ran. The painter saw us coming and waited.
        Friend: Got it! I got it! Thank you!""" if ning else """
        Me: Go and stand over there. You're never in any of your pictures.
        Friend: Oh. No, I'm not very…
        Me: You might need one. For the exchange.
        Friend: …Where should I look?""", pose="delighted")
    add("eaves_1", "The painter wanted one with him in it as well, on his own phone. Ning took about ten, to be safe." if ning
        else """
        I took three. He looked very worried in the first two.
        Then somebody drove past and shouted something, and he laughed, and I got that one.""")
    add("eaves_2", "Me: There goes our bus.")
    add("eaves_3", """
        Friend: It's fine, it's fine. He wants me to send him all of them! He didn't know anybody had pictures of it.
        Me: That's so nice.""" if ning else """
        Friend: That's all right.
        Friend: Oh. They wrote back. It's just a number.
        Me: That's good, isn't it?
        Friend: I think so. It means they've got it.""")
    add("eaves_4", """
        I sent Xia the time of the next bus.
        She sent me back a photo of an empty wall.""")
    add("eaves_5", """
        Xia: You two are hanging that bit.
        Me: That's fair.""", "venue")
    add("bus", """
        Friend: Come on, we'll miss it!
        Me: What about your sign?
        Friend: I can see it from here. It's fine.
        She looked back at it when we got on. I don't think it was fine.""" if ning else """
        Friend: That's ours.
        Friend: Did it say it went? The email. You saw it say “sent”, didn't you?
        Me: I saw it.""", pose="amused")
    add("ticket_1", """
        We sat right at the back, with the umbrella down by my feet.
        After a while the man next to me lifted up his shoe and looked at it. The umbrella had been dripping into it the whole time.""")
    add("ticket_2", "Me: {对不起！|Duì bu qǐ!|I'm so sorry!}")
    add("ticket_3", """
        He said it was only water.
        Friend: Have you got a pen? I want to draw them while I still remember.""" if ning else """
        He said it was only water.
        Friend: They've sent me a number. Have you got a pen? In case my phone dies.""")
    add("ticket_4", """
        All I had to write on was my bus ticket.
        """ + ("""She drew the two characters on the back. The bus kept turning corners, so they came out a bit wobbly.
        Friend: That's not bad, actually."""
               if ning else """He copied the number onto the back. The bus kept turning corners, so he did it again underneath, to be sure.
        Friend: Is that a one or a seven?
        Me: You wrote it."""))
    add("ticket_5", """
        Xia: You're early? I haven't even cleared the wall yet!
        Me: We can go away again.
        Xia: No! Take your coats off.""")
    story.scene = "bar"
    add("venue", f"""
        The bar smelled of floor polish. There were pencil marks all over one of the walls.
        {"Xia had hung everything else already, with a gap in the middle for ours." if "picture" in visited else "Our print went up first. Xia had a long look at the blue bit, and then she said nobody would notice."}
        {at.musician} was already there, over in the corner.
        Me: Oh, hi! This is {at.friend}. And this is {at.musician}.
        Friend: Hi.
        Musician: Hi.
        Then they both looked at me. I didn't really have anything else.""")
    check("glass", """
        Xia held out a poster and pointed at the front window.
        Xia: {贴在里面，别淋湿了。|Tiē zài lǐ miàn, bié lín shī le.|Stick it on the inside so it doesn't get wet.}""",
        "Inside the glass", "Outside the glass", """
        Xia: Where are you going?
        Me: You said… oh. {里面|Lǐ miàn|Inside}.
        Xia: It's raining!""")
    add("glass_ok", """
        Musician: I've got two songs. One of them's finished.
        Me: That's good! That's one more than we had.
        Musician: ……I need another week.""")
    add("audition_1", """
        The owner of the bar went outside to see how the poster looked.
        He stood there with his nose nearly on the glass, shaking his head.
        Xia turned a lamp on for him. He shook his head again.""")
    add("audition_2", """
        Xia: What does he want?
        Me: Maybe it's crooked.
        Xia: It's not crooked.""")
    add("audition_3", "Me: ……I think he's locked out.")
    add("audition_4", """
        Owner: Thank you. It's cold out there.
        Xia: How does it look?
        Owner: Hm? Oh, fine. Who's playing?""")
    add("audition_5", """
        Musician: Me. Could we keep that window shut? You can hear the buses.
        Owner: It's stuck shut.
        Musician: Good.""" if tong else """
        Musician: Me. Is that fridge going to be on in the evening?
        Owner: Where else would I put the beer?
        Musician: …Okay.""")
    add("audition_6", """
        She'd put a star on Xia's plan, to show where she wanted to sit.
        Xia: That's the cloakroom.
        Musician: It's the quietest bit.
        Xia: Nobody will be able to see you!""" if tong else """
        He walked up and down, clapping his hands every couple of steps.
        Owner: What's he doing?
        Me: He's listening to the room, I think.
        The owner thought about that, and then he went and switched the fan off.""")
    add("audition_7", """
        Xia: Well, I like it. Come and play for us next week, same time. Bring both of them.
        Musician: The other one isn't…
        Xia: Bring both!""")
    add("loan", """
        Friend: Take the umbrella! I've got a hood. You can give it back when we open.
        Me: Are you sure?
        Friend: Yes! Go!""" if ning else """
        Friend: You should take the umbrella. I live closer.
        Me: Are you sure?
        Friend: Yes.
        He doesn't live closer. I looked it up afterwards.""")
    story.scene = "studio"
    add("ring", """
        I was just getting my wet socks off when Yue rang.
        Yue: Hi! Xia says you got there. Did you really find a copy shop on your own?""", pose="think")
    add("need", """
        Me: Yeah! I asked somebody. She was really nice about it.
        Yue: I bet it was expensive.
        Me: No, not really.""")
    add("pages", "Yue: Oh, good. How much would it be for, um. A hundred pages?", pose="wry")
    add("hundred_1", "Me: A hundred? Is that single-sided or double?")
    add("hundred_2", "Yue: Does that matter? Is it by the page, or by the side?", pose="surprise")
    add("hundred_3", """
        Me: Oh. I didn't ask. I could go back tomorrow.
        Yue: No, no, no.""")
    add("hundred_4", "Yue: It's not urgent. It's not really anything.", pose="laugh")
    add("hundred_5", """
        Me: Is it for our lessons?
        I was a bit worried that it was for our lessons.""")
    add("hundred_6", """
        Yue: No! No. It's mine.
        Yue: There's one page I might want to… no. Never mind.
        Yue: Oh, that's the door. I've got to go! Dry your hair!""", pose="think")
    add("hundred_7", """
        After that it said she was typing for a really long time.
        In the end she just sent me a picture of the rain on her window.
        Me: Same here.""")
    add("end", """
        The umbrella was dry by the morning. I folded it up and put it next to the door so I'd remember to give it back.
        I didn't need it again. It got cold that week, but it didn't rain.""")
