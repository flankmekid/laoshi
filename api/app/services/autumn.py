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
        The right buzzer had tape over it that said KNOCK. I stood there for a bit before I did.
        I'd had seven lessons with Yue by now, but all of them were on my laptop, in my own room, where I could always turn the camera off.
        I'd practised one sentence on the way over. “Thank you for having me.” I said it to myself once more, and I knocked.
        The door opened straight away, and it wasn't Yue.""")
    add("frame", """
        It was a woman walking backwards, with one end of a very big framed photograph.
        Xia: Oh, good. Could you get the bottom?
        I got the bottom.
        Xia: You're Yue's student.""")
    add("yes", "Me: Yeah. Hi. Where's this going?")
    add("another", """
        Xia: Downstairs. No, wait. I still have to put the wire on the back. Let's just lean it on the wall.""")
    add("door_1", """
        Xia: Sorry, I know you've come for your lesson. I'll be out of your way in a minute.
        Xia: I said that to Yue at nine, actually.""")
    add("door_2", """
        I was still holding my end. I wasn't sure if I was allowed to put it down.
        It was heavy, and there was a big thumbprint on the glass that I was fairly sure was mine.""")
    add("door_3", "Yue: Xia, I said I'd help you with that one! Put it down!", pose="surprise")
    add("door_4", """
        And there was Yue, at the end of the hall.
        She was shorter than I'd thought. I'd only ever seen her sitting down.
        It was strange. I knew her laugh, and I knew all about her cousin, and I'd never been in the same room as her before.
        I forgot my sentence completely.""")
    add("door_5", "Me: Hi!")
    add("door_6", """
        Yue: Hi! You're here! You're really here!
        Me: Hi.
        That was twice now, and I didn't have anything to put after it.""")
    add("door_7", """
        I'd have waved, or shaken her hand, or something, but I was still holding the photograph.
        Xia: You can put it down, you know.""")
    add("pitch", """
        Yue: Come in, come in. This is Lin Xia. We were at school together. She's not always…
        Yue: Xia, is one of those mine?""", pose="wry")
    add("print_1", "Xia: No. I gave you yours in June.")
    add("print_2", """
        Yue: You gave me the glass! I carried it home on the bus, and it was just glass!
        Xia: There was a picture in it.
        Yue: There wasn't. I've had it on the wall since June. It's a very nice piece of glass.
        Xia: …So where's the picture?
        Yue: That's what I keep asking you!""", pose="tease")
    add("print_3", """
        Xia: Okay. I'll look when I get home. You, though, come here a second.
        Xia: You're late for work, and you're walking past these two. Which one do you stop for?""")
    add("framepick", """
        One was an empty street, around noon.
        In the other one a hand was reaching out of a dark shop to straighten a price tag.
        I don't know anything about photographs. I would have said so, but she'd already turned round to watch my face.""",
        [["The street. I want to know where it goes.", "streetprint"], ["The hand. That tag will fall again.", "handprint"]])
    add("streetprint", """
        Xia: Ha! Everybody says the hand.
        Xia: I like the street. My printer says there's nothing in it. I told him, that's what it's a picture of.
        Xia: Come closer, though. Look in the doorway.""", "same")
    add("handprint", """
        Xia: Right? I waited an hour for that hand. The tag kept falling down, and he kept coming out and fixing it.
        Xia: Okay, now look at the street one. Look in the doorway.""")
    add("same", """
        She held the small one up next to the doorway in the big one.
        Me: It's the same shop.
        Xia: It's the same shop! It's the same day! Nobody ever sees it.
        Me: I didn't either. You had to show me.
        Xia: I always have to show people. I can't stand next to it all night and point at the doorway.
        Xia: Well. I could.""")
    add("print_4", "Yue: How much wall are they giving you?", pose="think")
    add("print_5", """
        Xia: The bit by the toilets.
        Yue: Oh.
        Xia: It's a good bit! Everybody goes past it.
        Yue: No, I know.
        Xia: You said “oh”.
        Yue: I said it nicely.""")
    add("flyer", """
        Xia: It's a jazz bar, down by the university. I can have it for one night this winter, if I find somebody to play.
        Xia: And I don't want it to be just me on the walls. I want students. People who take pictures of the streets round here and never show anybody.
        Xia: You must know somebody like that.
        Me: Maybe one person.""",
        card="Open call|Our street|Student photographs · Winter")
    add("reply", """
        I knew exactly one person here who wasn't Yue, so it wasn't hard to choose.
        Friend: YES. How many signs does she want? I've got a whole street! I've got about four streets!
        Me: She says she's got four streets of signs.""" if ning else """
        I knew exactly one person here who wasn't Yue, so it wasn't hard to choose.
        Friend: I have six of a crossing. It's the same crossing.
        Friend: They're at different times of day. I don't know if that's interesting. It might only be interesting to me.
        Me: He's got six pictures of the same crossing. He's worried they're only interesting to him.""")
    add("thread_1", "Xia: I want all of them. Say I want all of them, and full size, please.")
    add("thread_2", "Friend: One of the shops is my aunt's, though. I don't know if that's cheating." if ning
        else "Friend: Some of them are through a bus window. I don't know if that's cheating.")
    add("thread_3", "Xia: Did you take them yourself?")
    add("thread_4", "Friend: {是我拍的。|Shì wǒ pāi de.|I took them.}")
    add("thread_5", """
        Xia: Then it isn't cheating.
        I'd been reading the two of them out loud to each other. After a while I noticed that I could just put them in a group chat, so I did.""")
    add("thread_6", """
        Xia: Right, that's me. It was nice to meet you.
        Me: You too. Do you want me to get the other end?
        Xia: No, no. Have your lesson.
        She took it down the stairs on her own. We stood in the hall and listened to her the whole way down.""")
    add("thread_7", "Yue: …She's fine. I think she's fine.", pose="wry", alone=True)
    add("desk", """
        Then it was quiet, and we sat down.
        On a screen you just start. Somebody says “can you hear me”, and then it's a lesson.
        Here I could hear the clock, and somebody's radio next door, and I had no idea what to do with my hands.
        Yue was looking for a page in her notebook. She'd already gone past it twice. I think she was nervous too, and that helped a bit.""")
    add("mic", "Yue: Okay. So. Can you hear me?", pose="surprise")
    add("joke", """
        Me: …Yes.
        Yue: Oh my god.
        Me: I can hear you fine.
        Yue: I always say it! I don't know how to start without it.
        Me: I was just thinking that.
        Yue: Were you? Oh, good.""")
    add("chair", """
        Yue: No, wait, this is no good. You're reading it upside down. Come round here.
        Yue: I did practise this, you know. I sat in your chair yesterday, to see what you'd see.
        Me: What did I see?
        Yue: My chair, mostly.""", pose="laugh")
    add("lesson_1", """
        So I went round. All the things I'd never been able to see were on this side.
        There were the books she put under the camera. There was the cup, a long way from the edge.
        It was all much smaller than I'd thought. I'd always imagined a big, tidy flat, because that was what the corner on my screen looked like.""")
    add("lesson_2", "Me: I thought there was another room. Behind that door.")
    add("lesson_3", """
        Yue: That's a cupboard.
        Me: Oh.
        Yue: Did you think I had a big flat?
        Me: A bit, yeah.
        Yue: It's the angle. I spent a whole evening on the angle.
        Yue: If I move the camera this much, you get the washing.""", pose="laugh")
    add("lesson_4", """
        She showed me the cupboard too, since I'd asked. There was a mop, and an ironing board, and the horse.
        She'd glued him onto a piece of cardboard.""")
    add("lesson_5", "Me: You kept him!")
    add("lesson_6", """
        Yue: I have to. There's a little boy on Tuesdays who won't start until he's said hello to him.
        Me: Does he get it right?
        Yue: Every time.
        I'd got the horse right in the end, too. It had taken me most of a lesson.
        Yue: He's six. It's different when you're six.""", pose="proud")
    add("lesson_7", """
        Yue: So! Today we're doing time. I picked it on purpose, because I'm hungry, and I've got another student at two.
        Me: So we're planning lunch.
        Yue: We're doing time.""", pose="explain")
    check("morning", """
        Yue: {我们十点上课，上一小时。|Wǒ men shí diǎn shàng kè, shàng yì xiǎo shí.|We start at ten and study for an hour.}""",
        "Finish at eleven", "Finish at ten", """
        That was when we started.
        She held up one finger. {一小时|Yì xiǎo shí|One hour}. I counted forward from ten.""", reverse=True)
    add("morning_ok", "Me: So we finish at eleven. And then how long does it take to get there?")
    add("lesson_8", """
        Yue: {去二十分钟，回来也要二十分钟。|Qù èr shí fēn zhōng, huí lái yě yào èr shí fēn zhōng.|Twenty minutes there, and twenty minutes back.}""")
    add("lesson_9", "Me: Twenty real minutes?")
    add("lesson_10", """
        Yue: Twenty minutes is twenty minutes. I've walked it hundreds of times.
        Me: You said five minutes last week.
        Yue: That was talking. This is walking.""", pose="tease")
    add("lesson_11", "Then she picked up the pen again and wrote “+10” on the calendar, quite small.")
    check("clock", """
        Yue: {下午两点我有课。|Xià wǔ liǎng diǎn wǒ yǒu kè.|I have a lesson at two this afternoon.}
        Yue: So when should we go?""", "Go out at eleven", "Go out at two", """
        Yue: No, that's when I have to be back here! {下午|Xià wǔ|Afternoon}. {两点|Liǎng diǎn|Two o'clock}.
        Me: Ah. Sorry. Right.""", card="Saturday|10:00 · Our lesson|14:00 · Next student", reverse=True)
    add("clock_ok", """
        Her phone buzzed. It was somebody who wanted an extra lesson.
        She looked at her calendar for a while. There was a block on Saturday evening that said WRITING, and she picked it up with her finger and moved it to Sunday.
        There was one on Sunday already. Now there were two, one on top of the other.
        I'd never seen her do that. On a screen you don't see what the other person's looking at.
        Me: What are you writing?
        Yue: Hm? Oh, nothing. That's just there so I don't book over it. Shall we go?""")
    if lake:
        story.scene = "lake"
        add("outing", """
            So we went to the lake.
            I'd asked her about this lake before I'd even packed, and I'd been a bit worried about seeing it. When you look forward to something for that long, it can go wrong.
            It was big, and a bit grey, and you couldn't see the other side. I liked it.
            Me: It's nice.
            Yue: You can say if it isn't.
            Me: No, it's really nice.
            Then she got hold of my sleeve and pointed.
            A man was crouching at the edge with an enormous camera, aiming it out at the water. There was a heron standing right behind him.""")
        add("tell", "Yue: He hasn't seen it. Do we tell him?", pose="tease")
        add("heron_1", "Me: I think we have to. What's “heron”?")
        add("heron_2", """
            Yue: {白鹭|Bái lù|White heron}. No, don't shout it! You'll scare it.
            Yue: Just tell him it's behind him. You know that one.""", pose="think")
        add("heron_3", """
            I did know that one. It had been on a worksheet, with a cat and a box.
            I'd never said it to a person, though. I'd only ever said it to Yue, and she already knew where the cat was.""")
        add("heron_4", """
            Me: Okay. I can say that.
            The heron took one step to the side.""")
        check("help", "Me: {在您后面！|Zài nín hòu miàn!|It's behind you!}", "Point behind him", "Point across the lake", """
            He looked at the lake, because that was where I was pointing.
            {后面|Hòu miàn|Behind}. I turned round and pointed the other way.""")
        add("help_ok", """
            He turned round, and he saw it, and he started taking pictures straight away.
            Me: Did you see that?
            Yue: The heron?
            Me: No, him! He turned round!
            Yue: Of course he turned round. You told him it was behind him.
            I know it doesn't sound like much. But I'd said something to a stranger, and he'd just done it, as if I was anybody.
            Yue was holding her phone up in the air. Somebody was playing the saxophone across the water, and she was recording it.""")
        add("bench_1", """
            The man came over to show us his screen. The heron had a fish in its beak.
            Me: Oh, wow. I didn't even see the fish.""")
        add("bench_2", "Photographer: {要一张吗？|Yào yì zhāng ma?|Would you like a copy?}")
        add("bench_3", """
            Me: {好，谢谢您。|Hǎo, xiè xie nín.|Yes, thank you.}
            He typed in my number and went back to look for the heron.""")
        add("bench_4", """
            We found a bench.
            Yue: You asked me about this, do you remember? You wanted to know if it was far.""", pose="welcome")
        add("bench_5", """
            Me: You said you could see it from your window.
            Yue: I did not.
            Me: You moved the camera and said “there”.
            Yue: Oh no. What did you see?
            Me: A tree.""")
        add("bench_6", """
            Yue: That's the right tree, though! In winter, when the leaves come down, there's a gap, and you can see… well. You can see some grey.
            I'd looked at that tree for quite a long time. I'd thought there was something wrong with my screen.
            Yue: It's better from here.
            Me: It is, yeah.""", pose="wry")
        add("bench_7", "The saxophone was still going. Whoever it was kept trying the same high note and missing it.")
        add("bench_8", "Me: Shouldn't we go? You've got a student at two.")
        add("bench_9", """
            Yue: One more. He's nearly got it.
            He didn't get it.
            Yue: He was nearly there, though.""")
        add("bench_10", """
            So we stayed for one more, and then for another one, and then he got it.
            Yue stood up and clapped, so I did too. I don't think he could hear us from there.
            Yue: Okay. Now we can go.""")
    else:
        story.scene = "shop"
        add("outing", """
            So we went for noodles.
            Me: Is this the place? With the shrimp?
            Yue: This is the place!
            She'd told me about it before I'd even packed. I'd thought about those shrimp a lot since then, and on the way here I'd started to worry that they couldn't be that good.
            The owner came over to ask how Grandma was. Yue had just filled her mouth, so she nodded and pointed at me.
            Me: Oh, I haven't met her. I've only heard her.
            Owner: Well, that's most of it.""")
        check("help", "Owner: {一人一半。|Yì rén yí bàn.|Half each.}", "Split the sides", "Give Yue both", """
            I pushed both plates over to Yue. It seemed polite.
            The owner pushed one of them back. {一半|Yí bàn|Half}.""")
        add("help_ok", """
            They were that good. I didn't say anything for a while.
            Yue: You've gone quiet. Is it okay?
            Me: No, it's really good. I've been thinking about it since the summer.
            Yue: The noodles?
            Me: Yeah.
            Yue: …I should've told you about some other things as well.
            Her phone was lying next to the stove. She said it was recording. She likes how it sounds in here.
            Through the serving hatch I could see more tables, and a teapot. There was a whole other shop back there.""")
        add("shortcut", """
            Yue: That's the teahouse.
            Me: So you can just walk through.
            Yue: You can just walk through! I went all the way round the block for a year. Nobody told me.""", pose="wry")
        add("saucer_1", "Owner: Your grandmother comes through every Thursday.")
        add("saucer_2", "Yue: She does not. She sends me round the outside! With all the towels!", pose="surprise")
        add("saucer_3", "Owner: She says if you come through here, you stop to eat.")
        add("saucer_4", """
            Yue: I don't stop to eat.
            Owner: Mm.
            Yue: …I don't always stop to eat.""")
        add("saucer_5", "Yue: Why are you looking at your bowl like that?", pose="tease")
        add("saucer_6", "Me: You drew this for me once. In our second lesson.")
        add("saucer_7", "Yue: Did I? Oh, and you said, what a nice boat!", pose="laugh")
        add("saucer_8", "Me: Well, it had an oar.")
        add("saucer_9", """
            Yue: That was the spoon.
            Me: …Oh.
            Yue: You thought it was a boat this whole time?
            Me: I thought it was something about Hangzhou. I thought I was supposed to know what it meant.
            I'd actually looked it up. There are a lot of boats in Hangzhou, so that hadn't helped.""", pose="wry")
        add("saucer_10", """
            She borrowed a pen and drew the bowl again on the back of the receipt. This time she put a little man in it, rowing, so that I'd be right.
            Yue: There. Now it's a boat.
            I asked if I could keep it.""")
    add("play", """
        We listened to the recording on the way back.
        Yue: {开始录了吗？|Kāi shǐ lù le ma?|Is it recording?}
        That was the first thing on it.""")
    add("cut", "Yue: Oh no. Can you cut that bit off?", pose="concern")
    add("most", """
        The next bit was me. I'd never heard myself speak Mandarin before.
        In my head I sounded fine. On the phone I sounded like somebody reading out a phone number.
        Me: Do I always sound like that?
        Yue: Like what?
        Me: Like that.""")
    add("late_1", """
        Yue: You sound careful. It's nice. It means I can understand you.
        Yue: In French I sounded like I was apologising. For a whole year, and nobody told me. I thought people were just being kind to me.
        I played it again. It still sounded like a phone number, but maybe a bit less.
        Yue: What time is it?""", pose="think")
    add("late_2", "Me: Twenty past one.")
    add("late_3", "Yue: Already? No, that's fine. That's forty minutes. We can walk.", pose="surprise")
    add("late_4", "Me: We're already walking.")
    add("late_5", "Yue: Then we can walk slowly.", pose="wry")
    add("late_6", """
        I was nearly home when she sent me next week's homework. Underneath it she'd put “See you Saturday”.
        And then I remembered my sentence. “Thank you for having me.” I never did say it.""", alone=True)
    add("end", """
        There was a message from Xia, too.
        Xia: Can you two bring the posters to the teahouse next week? I think I've found somebody to play!
        I said yes, and then I looked up “poster”.""")


def two_bowls(story, at):
    add, check, tong, lake, visited = story.add, story.check, at.tong, at.lake, at.visited
    story.scene = "teahouse"
    add("start", """
        I had one job that day, and it was to bring the posters, and I'd done it.
        Yue was holding a wooden rail against the teahouse wall with both arms. The owner was next to her, squinting at a spirit level.
        I said hello. Nobody was really in a position to say it back.""")
    add("railtest_1", "Owner: Your end's low.")
    add("railtest_2", """
        Yue: It's on the mark.
        Owner: It's low.
        Yue: You made the mark!""", pose="concern")
    add("railtest_3", "Owner: Then the mark's low.")
    add("railtest_4", """
        He rubbed it out and drew another one. There were already five or six up there. I think they'd been doing this since breakfast.
        Yue: My arms hurt.
        Owner: This was your idea.
        Yue: It was Xia's idea!""")
    add("railtest_5", "Me: Is Xia here? I can take one end, if you want.")
    add("railtest_6", """
        Yue: No, no, don't. If I let go now we have to start again.
        Yue: She's in the back, on the phone to the printer. She's been in there for an hour.
        Yue: I keep hearing her say “no”.""", pose="wry")
    add("railtest_7", """
        I leaned the posters up in the driest corner I could find, and then I didn't know what to do with myself.
        I'm not good at watching other people work.""")
    add("order", """
        Yue: Oh, have you eaten? You could get us some lunch!
        Me: Sure.
        Yue: It's just through the courtyard. Get me anything. Whatever you're having.
        Yue: Oh, except…""", pose="think")
    add("onion", "Yue: {不要葱，谢谢。|Bú yào cōng, xiè xie.|No spring onion, please.}", pose="explain")
    add("count_1", "Me: No spring onion. For both of us?")
    add("count_2", """
        Yue: No, you have it! It's only me. I'm teaching pronunciation after this.
        Yue: Last week I did a whole hour with a bit of it in my teeth. An hour of “watch my mouth”.""", pose="think")
    add("count_3", "Me: And nobody said anything.")
    add("count_4", """
        Yue: One of them did, at the end. He hadn't wanted to be rude.
        Me: Oh no.""", pose="wry")
    add("count_5", """
        So now I had a second job. Two bowls, and one of them without spring onion.
        I said it to myself a few times. It isn't a hard sentence. But if you lose the one little word in the middle, you've asked for onion.""")
    add("intro", f"""
        Then somebody came in from the back with a pair of headphones round their neck.
        Yue: Oh, you haven't met! This is {at.musician}. From architecture.
        Me: Hi.
        Musician: Hi.
        Yue: Xia needs a recording for the show, so we have to find somewhere quiet.""")
    add("noise", """
        Musician: It isn't in here.
        Me: It seems pretty quiet.
        Musician: There's the fridge.
        I listened. She was right. And once I'd heard it I couldn't stop hearing it.""" if tong else """
        Musician: Can you say something? From over there.
        Me: Um. What should I say?
        Musician: That's enough, thanks.
        Musician: There was a buzzing under your voice.
        He played it back to me, and there it was. After that I couldn't stop hearing it.
        Musician: It's the fridge.""")
    add("measure_1", "Me: Maybe they could unplug it for a bit.")
    add("measure_2", """
        Musician: I asked. He said I could come back when he's sold the fish.
        Me: What fish?
        Musician: It's full of fish.""")
    if tong:
        add("margin", """
            She had a sketchbook with her. She saw me looking at it, and after a moment she held it out.
            It was the room we were in, with every single table.
            Me: That's really good.
            Musician: The fridge is wrong. I've done it three times and it's still wrong.""")
        add("verse", """
            There was writing all over it as well. It went up the side of the door and along the top, and I had to turn the book round to follow it.
            Me: Is this a song?
            Musician: ……Yes. Sorry. I ran out of paper.""")
        add("margin_reply", "Me: Is it the one for the show?")
        add("margin_answer", """
            Musician: If I finish it.
            She took the sketchbook back. It wasn't rude, or anything. She just shut it and held on to it.
            Musician: It's nearly finished. It's been nearly finished since spring.
            Me: What's missing?
            Musician: The end.""")
    else:
        add("margin", "Musician: Can you do it again from the door? Just count to three.")
        add("verse", "Me: {一，二，三。|Yī, èr, sān.|One, two, three.}")
        add("margin_reply", """
            He played me back. I sounded very serious, and right over the three there was a clunk.
            Me: Was that me?""")
        add("margin_answer", """
            Musician: No, that's the fridge switching itself on. It does it every forty-six seconds.
            Me: You timed it?
            Musician: I've been here since nine.
            Musician: The song's three minutes long. I'd have to stop for the fridge four times.
            Me: Right.""")
    add("measure_3", "Me: What about outside? There's the courtyard.")
    add("measure_4", "Musician: There's a man out there with a drill.")
    story.scene = "courtyard"
    add("measure_5", """
        We went and looked at him through the glass in the door. He had a lot of holes left to do.
        But then he put the drill down, sat on the step and opened a lunch box.""")
    add("measure_6", """
        Musician: ……I wonder how long he takes for lunch.
        Me: Half an hour, maybe.
        Musician: Okay. Okay, I'll get my things.""")
    story.scene = "shop"
    add("lunch", """
        Lunch. I was supposed to be getting lunch.
        The noodle shop was full. The owner recognised me from Saturday, and I was so happy about it that I forgot what I was going to say.""" if not lake else """
        Lunch. I was supposed to be getting lunch.
        The noodle shop was at the other end of the courtyard. It was full, and I ended up squeezed against the counter with somebody's elbow in my back, saying my sentence to myself.""")
    add("here", "Owner: {在这儿吃吗？|Zài zhèr chī ma?|Eating here?}")
    add("counter_1", "Me: {打包，谢谢。|Dǎ bāo, xiè xie.|To go, please.}")
    add("counter_2", "Owner: {几碗？|Jǐ wǎn?|How many bowls?}")
    add("number", """
        I held up two fingers, but she was looking at the pot.
        So I had to say it. I knew the word for bowls, and I knew the word for people, and for a second I honestly couldn't have told you which was which.""",
        [["两碗 · Two bowls", "two"], ["两位 · Two people", "people"]])
    add("people", """
        Owner: Two people? You're sitting down?
        Me: No, no. Sorry. To go.""", "two")
    add("two", "Me: {两碗。|Liǎng wǎn.|Two bowls.}")
    add("counter_3", "Owner: {两碗都要葱吗？|Liǎng wǎn dōu yào cōng ma?|Spring onion in both?}")
    add("garnish", """
        There it was. The onion.
        I'd been so worried about getting Yue's right that I'd never thought about mine.""",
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
        {打包，两碗，一碗不要葱。|Dǎ bāo, liǎng wǎn, yì wǎn bú yào cōng.|Two bowls to go, one without spring onion.}
        That was the longest thing I'd ever ordered, and she just nodded and shouted it at the cook.
        He put the lids on. I'd been so busy listening to her that I hadn't watched him, and now I didn't know which one was which.""",
        "Mark the plain lid for Yue", "Mark the green lid for Yue", """
        Cook: No, no.
        {不要葱|Bú yào cōng|No spring onion}. He tapped the other lid.""", reverse=True)
    story.scene = "courtyard"
    add("bowls_ok", f"""
        I walked back very slowly, with one hand under the bag. I was working out how I'd tell Yue. I was going to say it as if it was nothing.
        Then the bag broke.
        I got both bowls onto the wall in time, and after that I just stood there and blew on my fingers.
        {at.musician} was under the arch, trying out the recorder. The man with the drill was still eating.""",
        [["Ask for a hand with lunch", "carry"], ["Offer to hold the recorder", "record"]])
    add("carry", """
        Me: Sorry, could you give me a hand with these? My bag broke.
        Musician: Sure. I'll take the… ow.
        Me: Yeah.
        Musician: Let's wait a minute.
        So we sat on the wall next to the soup and waited for it to cool down.
        Musician: Are you coming to the show?
        Me: I think so. If I'm invited.
        Musician: You could sit at the back. I never know if people can hear the words back there. I always ask, and they always say it was lovely.
        Me: That's not very useful.
        Musician: No.""")
    add("hand_1", "Me: I'd tell you. I just don't know how I'd do it, if you're in the middle of playing.")
    add("hand_2", "Musician: You could put your hand up. If you can't hear me.")
    add("hand_3", "Me: Okay. I can do that.")
    add("hand_4", """
        Musician: It'll be dark, though.
        Musician: We could try it. If you go over there.""")
    add("hand_5", """
        I went over to the far end of the courtyard and put my hand up. I felt like I was asking to go to the toilet.
        Musician: I can see it!
        Me: That's good!
        Musician: But it's daytime!""")
    add("hand_6", """
        She looked round for something bigger than a hand, and she picked up the lid from my bowl.
        Then she got out a thick black pen and drew an onion on it. It took her a while. She did the roots and everything.
        Musician: There. Hold that up. It's white, so I'll see it.""" if tong else """
        He looked round for something bigger than a hand. Then he took the receipt off the other bowl and opened it out.
        Musician: Wave this. It's white, so I'll see it.
        Me: It's quite small.
        Musician: Wave it a lot.""")
    if tong and "plain" in visited:
        add("crossed", """
            Me: There isn't any onion in that one, though. There isn't any in either of them.
            Musician: Oh.
            She looked at the lid for a while. I could tell that it was bothering her.
            Then she got out a ruler and crossed the onion out.""")
    add("pocket", "I said I'd bring it to the show. I washed the lid that evening and put it in my bag." if tong
        else "I said I'd bring it to the show. I put it in my wallet so that I wouldn't throw it away.", "rail")
    add("record", """
        Me: I can hold that for you, if you like. I've got to let these cool down anyway.
        Musician: Oh. Thanks. A bit nearer the arch.
        Musician: And don't breathe. Sorry. You can breathe. Just not on it.
        Me: Okay.""")
    add("arch_1", """
        I held the recorder as far away from me as I could.
        It was just one verse. I didn't catch all the words, but I liked it. My arm was starting to shake.
        Then a scooter turned in at the far end. I thought that was the end of that, but the man saw the recorder and switched his engine off.""")
    add("arch_2", """
        Musician: Go left a bit. Where the bricks change colour.
        Me: Here?
        Musician: Yes. It sounds different there. I don't know why, it's the same wall.
        Me: Huh.""" if tong else """
        Musician: That was a good spot. Stay exactly there. I'm going to draw round your shoe.
        Me: My shoe?
        Musician: So we can find it again.""")
    add("arch_3", """
        We did another verse from there. The last word came back off the far wall a tiny bit late.
        Behind it you could hear the man pushing his scooter past us, trying to be quiet.""")
    add("arch_4", "Me: Sorry, you can hear him walking. We could do it again.")
    add("arch_5", "Musician: No, I like him. He didn't have to switch it off.")
    story.scene = "teahouse"
    add("rail", """
        When we got back the rail was up, and Yue was sitting underneath it with her arms hanging down.
        Me: It's straight!
        Yue: Don't look at it too long.
        I put the bowls down in front of her. I'd been looking forward to this part.""", alone=True)
    add("lunchbreak_1", "Yue: Oh, they're still hot! Thank you. Was it busy?", pose="welcome")
    add("lunchbreak_2", "Me: A bit. It took me a while.")
    add("lunchbreak_3", "Yue: With the ordering?", pose="tease")
    add("lunchbreak_4", "Me: No, with the bag. It broke. The ordering was all right.")
    add("lunchbreak_5", """
        Yue: On your own? The onion and everything?
        Me: Yeah.
        Yue: Say it exactly how you said it.
        So I said the whole order again, and she put her chopsticks down to listen.
        Yue: And she understood you!
        Me: She shouted it at the cook.
        Yue: She shouted it at the cook!""", pose="proud")
    add("lunchbreak_6", """
        I'd meant to say it as if it was nothing. I couldn't keep my face straight.
        Yue: That's what she does with everybody! That's a normal order!
        Yue: Eat, eat. Before it goes cold.""")
    add("caller", """
        Then her phone rang. She held it away from her ear, so I could hear it too.
        Grandma: {你们在吃饭吗？|Nǐ men zài chī fàn ma?|Are you two eating?}""")
    add("lunchbreak_7", """
        Yue: Yes, we're eating. Yes, I've got the towels.
        Yue: Thursday? What's wrong with Friday?
        Yue: …Okay. Okay! I'll ask.""")
    add("end", """
        Yue: Grandma's playing cards on Thursday, and she needs somebody to help at the stall.
        Yue: She wants to know if you'd come. You can say no.
        Me: She asked for me?
        Yue: She says I talk about you all the time.
        Yue: So I might as well bring you.
        I'd only ever heard her shouting. I'd listened to that video about thirty times.
        Me: Okay. What should I bring?
        Yue: Nothing. Just come.
        Yue: …Maybe iron a shirt.""", pose="welcome")


def tea_stall(story, at, key, state, run, gift):
    add, check = story.add, story.check
    story.scene = "stall"
    if key == "a05":
        add("start", """
            I'd ironed a shirt for this. I'd ironed it twice, because the first time I put a new crease in it.
            There was a woman at the card table already. She had a piece of chalk in one hand, and she was looking at her watch.
            Every time a minute went by, she gave herself a point.""")
        add("chalk_1", "Auntie Fang: You're eight minutes late.")
        add("chalk_2", "Grandma: {你昨天也迟到了。|Nǐ zuó tiān yě chí dào le.|You were late yesterday.}")
        add("chalk_3", "Auntie Fang: We didn't play yesterday.")
        add("chalk_4", "Grandma: {就是啊。|Jiù shì a.|Exactly.}")
        add("chalk_5", """
            So that was Grandma.
            I knew that voice better than I knew most people's. I'd played the same half a minute of it until I didn't need the video any more. And it belonged to a very small woman with a tea towel over her shoulder.
            She wiped the eight points off the board with her sleeve.
            Auntie Fang: Hey!""")
        add("chalk_6", "Yue: That's Auntie Fang. If she asks, we were here before two.", pose="tease")
        add("chalk_7", "Me: It's ten past.")
        add("chalk_8", """
            Yue: I know. Can you hold these for me?
            Me: Sure.""", pose="wry")
        add("chalk_9", """
            It was a big pile of towels, with something wrapped up in the middle. I could see a handle sticking out.
            It was the cup. The one from the video.
            I'd never even spoken to Grandma, and I already knew she wasn't going to like that.""")
        add("cup", "Grandma: {你怎么把那个杯子带来了？|Nǐ zěn me bǎ nà ge bēi zi dài lái le?|Why did you bring THAT cup?}")
        add("own", "Yue: You said to bring my own cup!", pose="surprise")
        add("bag", "Grandma: {快放回包里！|Kuài fàng huí bāo lǐ!|Put it back in the bag!}")
        met = {
            "tell": "This is the student who told me I'd put the wrong video up.",
            "quiet": "This is the one who knew about the video and didn't tell me. For weeks.",
        }
        add("intro", f"""
            Yue: Grandma. {met.get(state.get("disclosure"), "This is my student, from the computer. The one with the horse.")}
            I'd practised this one as well. This time I actually got to say it.
            Me: Hello. It's very nice to meet you.
            Grandma looked me up and down. I was glad about the shirt.""", pose="wry")
        add("hear", "Grandma: {能听见我在楼下说话吗？|Néng tīng jiàn wǒ zài lóu xià shuō huà ma?|Could you hear me, down there?}")
        add("clear", "Me: {听得很清楚。|Tīng de hěn qīng chu.|Very clearly.}")
        add("voice_1", """
            Grandma: {你听见什么了？|Nǐ tīng jiàn shén me le?|What did you hear?}
            The card table had gone quiet. They all wanted to know.""")
        add("memory", "Yue was shaking her head at me, very slightly.",
            [["Mention the bamboo shoots", "bamboo"], ["Imitate the shout", "imitate"]])
        add("bamboo", "Me: {您说要买笋。|Nín shuō yào mǎi sǔn.|You said you had to buy bamboo shoots.}", "shoots")
        add("imitate", """
            I don't know why I did it. I'd practised it so many times, and nobody had ever asked.
            Me: {月！！|Yuè!!|YUE!!}""")
        add("answering", """
            Yue: What?
            Yue: ……
            Yue: That was you? I thought that was her! Don't ever do that again.
            Me: Sorry.
            Grandma was laughing so much that she had to put her cards down.""", pose="surprise")
        add("shoots", "Grandma: {去晚了，好的都卖完了。|Qù wǎn le, hǎo de dōu mài wán le.|We went too late. The good ones were gone.}")
        add("voice_2", "Yue: You said you liked the little ones!", pose="concern")
        add("voice_3", "Grandma: {我那是客气。|Wǒ nà shì kè qi.|I was being polite.}")
        add("voice_4", """
            Yue: That was in August! You had two helpings!
            Grandma waved a hand at her and went back to her cards.
            Yue: I've been buying her the little ones ever since!
            We took the tray into the back and dried it together. It was a relief to have something to do with my hands.
            Me: I think that went all right.
            Yue: She asked you something. She doesn't ask people things if she doesn't like them.
            Me: Really?
            Yue: Really.""")
        add("empty", """
            There were three of them playing, and a place laid for a fourth. Somebody had left a chipped cup there upside down.
            I wanted to be useful, so I turned it the right way up.
            Grandma turned it back.
            I'd only been there for a quarter of an hour, and I'd already done something wrong.""")
        add("waitcup_1", "Me: Sorry. Is it broken?")
        add("waitcup_2", "Yue: No, no. Feel underneath.", pose="think")
        add("waitcup_3", """
            It was only chipped on the bottom. You could have drunk out of it perfectly well.
            Yue: It's upside down because she's not here yet. It's her cup.
            Me: Just hers?
            Yue: Just hers.""")
        add("waitcup_4", "Auntie Fang: {她来吗？|Tā lái ma?|Is she coming?}")
        add("waitcup_5", "Grandma: {她去接她老伴了。|Tā qù jiē tā lǎo bàn le.|She's gone to fetch her husband.}")
        add("waitcup_6", "Auntie Fang: He knows where we are.")
        add("waitcup_7", """
            Grandma: They've changed his bus. Last week he missed the stop.
            Auntie Fang: Oh.
            Auntie Fang: Did he get home all right?
            Grandma: He got home.
            Nobody said anything for a bit after that. Auntie Fang put the cards into a neat pile, and then she did it again.""")
        add("waitcup_8", """
            The water was ready, so I brought the pot over and filled the other cups. That left the chipped one.
            I had my hand on it when Grandma put hers on the tray.""")
        check("pour", "Grandma: {等一下。|Děng yí xià.|Wait a moment.}", "Leave it upside down", "Pour now", """
            I'd already started pouring. She got her own cup under it just in time.
            Me: Sorry! Sorry.
            {等|Děng|Wait}, she said again. She didn't seem angry.""", reverse=True)
        add("pour_ok", """
            Yue: She likes it really hot, so there's no point doing it now. She'll turn it over when she gets here.
            Me: So I just leave it.
            Yue: Just leave it.""", pose="tease")
        add("return", """
            She came about ten minutes later, and she had a tall old man by the sleeve.
            She put him in the chair by the heater and did up his top button. Then she sat down, turned her cup over, and held it out for me to fill.""")
        add("game_1", "Fourth player: {这是刚泡的吗？|Zhè shì gāng pào de ma?|Is this fresh?}")
        add("game_2", "Grandma: {你看着我倒的。|Nǐ kàn zhe wǒ dào de.|You watched me pour it.}")
        add("game_3", "Fourth player: Not mine. His.")
        add("game_4", """
            His was from the old pot. That was my fault, I'd just picked up the nearest one.
            Grandma swapped it for hers before I could do anything, and she didn't say a word about it.
            I don't think he noticed. He said it was very good tea.""")
        add("game_5", "Me: Do they do this every week?")
        add("game_6", """
            Yue: Every Thursday. And Friday, if somebody's losing.
            Yue: They were doing it before I was born. There used to be more of them.
            Me: Oh.""")
        add("game_7", """
            Auntie Fang dealt the cards. There were five hands.
            Me: There's only four of you.
            Auntie Fang: Hm?
            She looked at the fifth one for a second, and then she took it back.""")
        add("game_8", "Grandma: {给我十分钟。|Gěi wǒ shí fēn zhōng.|Give me ten minutes.}")
        add("game_9", """
            Yue: That means an hour. I'll look after the stall. You don't have to stay, if you've got homework.
            I did have homework.
            Me: I can stay.""", pose="tease")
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
        Me: She didn't say anything.
        Yue: No, that's good. If it was bad she'd say.""")
    add("steep_1", "Grandma: {太烫了，等一会。|Tài tàng le, děng yí huì.|Too hot. Wait a bit.}")
    add("steep_2", """
        So I stood there with the pot and waited a bit. I didn't know how long a bit was. I watched her cards and tried to look as if I did.
        Then I went round again. The fourth player had put her cup out ready.
        Fourth player: Oh, that's better. Thank you, dear.""")
    add("steep_3", "Fourth player: Will you have this one tomorrow?")
    add("steep_4", "Me: Tomorrow? I'd have to check. I've got a class until three, but I could come after that…")
    add("steep_5", """
        Fourth player: ……I meant the tea. I wanted to buy some.
        Me: Oh! Sorry. I'll ask.
        Fourth player: You could come as well.""", "done")
    check("plants", """
        There was a row of plants along the back, and each pot had a chopstick stuck in it.
        Grandma: {这盆不用浇水。|Zhè pén bú yòng jiāo shuǐ.|This one doesn't need water.}""",
        "Water the dry pot", "Water the damp one", """
        She caught the watering can before I could start.
        {不用|Bú yòng|No need}. She pulled the chopstick out to show me. It was wet all the way up.""", reverse=True)
    add("plants_ok", """
        When I'd finished she broke a piece off one of them and pushed it into an empty pot.
        She asked me how to write my name. I wrote it on a label for her, and she stuck it in the soil.""")
    add("leaves_1", "Me: Is that one mine? I could take it home with me.")
    add("leaves_2", "Grandma: {等它长根。|Děng tā zhǎng gēn.|When it has roots.}")
    add("leaves_3", """
        The pot next to mine had a label too. It was an old one, and I could only just read it. It said Yue.
        Me: Is this yours?""")
    add("leaves_4", """
        Yue: Oh, that. I've had that since I was eleven.
        Me: But it's still here.
        Yue: I ask her every spring if it's ready. She says, next month.""", "done", pose="wry")
    check("meal", """
        There was a lot of supper. I'd thought I was staying for a snack.
        Grandma: {给她留一点。|Gěi tā liú yì diǎn.|Save her some.}
        One of the players was still over at the counter, arguing about her change.""", "Set a portion aside", "Finish the plate", """
        I already had the last piece in my chopsticks.
        {留|Liú|Keep some back}. I put it back.""")
    add("meal_ok", """
        Then everybody else put something on that plate too, and by the time she sat down it was a lot of supper.""")
    add("extra_1", "Fourth player: {这是给谁的？|Zhè shì gěi shéi de?|Who's this for?}")
    add("extra_2", "Me: {给您的。|Gěi nín de.|For you.}")
    add("extra_3", """
        Fourth player: All of this? I can't eat all of this.
        She cut it in half and put one of the halves on my plate.
        Me: Oh, no, I've already…
        Fourth player: Eat, eat.
        I was full. I ate it anyway.""", "done")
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
        Afterwards I did the washing-up. I put the chipped cup back the way it had been, upside down.
        I didn't think anybody was looking. But when I came out again Grandma moved her bag off the chair next to her, so I sat down there, and I stayed until it got dark.""")
    add("chalkphoto_1", """
        Before I left I took a picture of the scoreboard. I just wanted to have it.
        Then Grandma wiped the board clean.""")
    add("chalkphoto_2", "Grandma: {发给我。|Fā gěi wǒ.|Send me that.}")
    add("chalkphoto_3", "Me: The score? But you've just wiped it off.")
    add("chalkphoto_4", "Grandma: {擦之前拍的。她欠我两分。|Cā zhī qián pāi de. Tā qiàn wǒ liǎng fēn.|You took it before I wiped it. She owes me two points.}")
    add("chalkphoto_5", """
        She took the phone out of my hand to put her number in. It wanted a profile picture, so she took one of the kettle.
        Yue: Did you just give her your number?
        Me: She gave me hers.
        Yue: Oh, she'll write to you, you know. She gets up at five.
        Me: That's all right.""")
    gift()
    if key == "a05":
        add("end", """
            When I got home there was chalk all over my good shirt. It must have been there all afternoon, and nobody had told me.
            Xia: Photo walk tomorrow! Has anyone got an umbrella?
            Me: I didn't know it was going to rain.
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
        It wasn't there today. I did look.""" if lake else """
        So this was West Lake. I'd been here since September and I still hadn't seen it.
        I couldn't really see it now, either. There was so much mist that I could see about ten metres of it.""") + """
        Xia had given us one of her prints to carry to the bar, in a cardboard folder. She'd said it was very simple. We had to carry it, and it had to stay flat.
        Then it started to rain.""")
    add("drops_1", """
        Friend: Umbrella! Put the umbrella up!
        Me: It is up!
        Friend: Not over me, over the picture!""" if ning else """
        Friend: It's okay. I've got plastic sleeves. From orientation.
        Me: How many?
        Friend: Quite a lot.""")
    add("drops_2", """
        She unzipped her coat and put the whole folder up her jumper. One corner was sticking into her chin, so she had to walk with her head back.
        Me: Do you want me to take it?
        Friend: No, it's flat. She said flat.""" if ning else """
        The small sleeves were too small. The big ones were too small as well, but not by as much.
        He put one on from each end, and there was still a bare strip across the middle.
        He put his arm over the bare strip, and we kept walking.""")
    add("drops_3", "Me: How far is it to the bar?")
    add("drops_4", "Friend: Two stops. But the bus only comes every half an hour.", pose="concerned")
    add("drops_5", """
        Then Xia rang.
        Xia: I'm at the bar! Where are you?
        Me: By the lake. It's raining a bit.
        It was raining a lot.
        Xia: How's my print?""")
    add("status", """
        I had a look. There was a thin blue line in the margin that hadn't been there before. The ink was running.""",
        [["Send a close-up", "damage"], ["Ask how much margin she needs", "margin"]])
    add("damage", """
        Xia: Oh, that's fine. That's only the margin, I can cut that off. Just don't let it get to the building.
        I looked at it again. It was very close to the building.""", "dry")
    add("margin", """
        Xia: About a finger. Why?
        Me: No reason.
        Xia: Why, though?""")
    add("dry", """
        Me: It's a tiny bit blue at the edge. We're going to find a roof.
        Xia: Okay. Okay. Run, please. Don't bend it.""")
    add("drops_6", """
        There was a shed for the gardeners a bit further along. A man was putting his cart away in it, and he moved over so that we could fit in too.
        It had a tin roof. Once the rain really got going, we had to shout.""")
    if ning:
        add("reason", """
            Friend: My hours went through yesterday! I'm done!
            Me: Congratulations!
            Friend: I don't have to be here at all! I could be in bed!""", pose="concerned")
        add("ask", "Me: So why aren't you in bed?")
        add("why", """
            Friend: You see that sign over there? The old one? They're painting over it this week.
            Friend: There are only two characters left. I've walked past it every day and I never took a picture of it, because it was always going to be there.
            It was a bit of faded red on a wall. I'd walked past it too, and I'd never even noticed that it said anything.""")
        add("oldsign", """
            Friend: I saw him paint it, you know. I was six.
            Friend: He kept leaving his glasses at the bottom of the ladder. So he'd do a bit, and climb all the way down, and put his glasses on, and look at it, and climb all the way back up.""")
        add("saw", "Me: And you watched all of that.")
        add("kid", """
            Friend: All afternoon! I was on the counter in my aunt's shop. She'd given me some sunflower seeds to keep me quiet.
            Friend: I thought it was the best job in the world. He got to write on the actual street.""")
        add("crop", """
            Friend: You see the dot? There isn't supposed to be a dot there. He told me there was a nail in the wall, and he had to cover it up.
            Me: That's clever.
            Friend: My aunt says there wasn't a nail. She says he sneezed.
            Friend: There was a nail.""")
    else:
        add("reason", "Friend: I sent it, by the way.", pose="concerned")
        add("ask", """
            Me: Sent what?
            Friend: The application.""")
        add("why", """
            Friend: Ten minutes ago, at the bus stop.
            Friend: Could you look at my phone for me? I've looked at it so many times that I can't tell any more.
            I had a look.
            Me: It says sent.
            Friend: Okay.
            Friend: Is it green?
            Me: It's green.""")
        add("apply", """
            Me: You did it, then. That's really good.
            Friend: There was one question I left till last. “Describe a time you helped someone in a new place.”""")
        add("helped", """
            Me: You wrote about me?
            Friend: Sorry. I should've asked you first.
            Me: No, I don't mind. Did you put in the thumb?""")
        add("honest", """
            Friend: I put all of it in. The thumb, and the wrong gate.
            Friend: My mother says I should take it out. She says it makes me sound like I'm not very good at helping people.""")
        add("kept", """
            Me: I like the thumb.
            Friend: I left it in.
            He lifted his arm to check on the print, and put it back.
            Friend: I keep thinking about getting off the plane. I don't know where anything is, and I've got one sentence ready, and it's the wrong sentence.
            I wanted to tell him that it would be fine. But I still remembered the airport, and it hadn't exactly been fine.
            Me: It's horrible for about a day.
            Friend: Only a day?
            Me: Maybe four. Then you know where one shop is, and you just keep going to that shop.
            Friend: ……Okay. I can do four.""")
    add("lens_1", """
        Friend: We need a copy shop. They'll have a proper cover for this. Could you go and ask somebody? I can't bend.""" if ning else """
        Friend: We need a copy shop. They'd have a bigger sleeve. Could you go and ask somebody? I can't let go of this bit.""")
    add("wet", """
        I'd have rung Yue, but she was teaching.
        I always rang Yue. I had the phone in my hand already. I looked at it for a moment, and then I put it back in my pocket and went out into the rain.
        There were plenty of people, but they all looked like they were in a hurry. I waited for one who didn't, and there wasn't one.""")
    add("where", "Me: {请问，复印店在哪儿？|Qǐng wèn, fù yìn diàn zài nǎr?|Excuse me, where's the copy shop?}")
    check("turn", "Passerby: {过马路，往左走。|Guò mǎ lù, wǎng zuǒ zǒu.|Cross the road and go left.}",
          "Cross and turn left", "Stay on this side", """
        I thanked her and set off, and she called me back.
        Passerby: No, no! {过马路|Guò mǎ lù|Cross the road}. You have to go over there first.""", reverse=True)
    add("turn_ok", "Passerby: {就在车站旁边。|Jiù zài chē zhàn páng biān.|It's right by the bus stop.}")
    add("rideBefore_2", "Me: {谢谢，在左边，对吗？|Xiè xie, zài zuǒ bian, duì ma?|Thank you. On the left, right?}")
    add("rideBefore_3", """
        Passerby: That's right. Your Mandarin's very good!
        People say that when you've said about six words. Yue had warned me about it. I was still happy about it all the way over the crossing.""")
    add("rideBefore_4", "Then I remembered that the print was still in the shed, and I had to go back for it.")
    story.scene = "copyshop"
    add("rideBefore_5", """
        The man in the copy shop took it out of the folder very carefully and laid it on the counter. He switched on another light.
        There was a little blue patch where the sky met the roof. So it had got to the building after all.
        Me: Is it bad?
        Owner: It's wet.
        I'd have to tell Xia. I tried out a few ways of saying it in my head, and none of them were any good.""")
    add("rideBefore_6", "Owner: {多大的？|Duō dà de?|What size?}")
    add("rideBefore_7", """
        I had no idea how you said the size. It had never come up.
        Me: {能装下这张就行。|Néng zhuāng xià zhè zhāng jiù xíng.|Anything this one fits in.}""")
    add("rideBefore_8", "Owner: This one, then. And you'll want something for the corners.")
    add("rideBefore_9", """
        He did the corners himself, all four of them, while we stood there and dripped on his floor. Then he only charged us for the sleeve.
        Me: You forgot the corners.
        Owner: It's only corners. Go on, before it starts again.""")
    story.scene = "rain"
    add("rideBefore_bus", """
        So the print was safe, more or less. I hadn't realised how worried I'd been until I noticed that I was hungry.
        """ + ("""Across the road a man was going up a ladder with a pot of white paint.
        Friend: Oh no. He's starting.""" if ning
               else """The rain had nearly stopped, and there was some light coming through over the lake.
        Friend: Oh, that's nice. Look at that.""") + """
        And then the bus came round the corner, five minutes early.""",
        [["Double back for the picture", "picture"], ["Catch the bus", "bus"]])
    add("picture", """
        Me: Go on! Go and get it! There'll be another bus.
        Friend: Are you sure?
        Me: Yes! Go!
        We ran. The painter saw us coming, and he held his brush up out of the way and waited.
        Friend: Thank you! Sorry! Just one!
        Friend: …Just one more!""" if ning else """
        Me: Go and stand over there. You're never in any of your pictures.
        Friend: No, I'm not very…
        Me: You'll need one. For the exchange.
        Friend: What do I do with my arms?
        Me: Nothing. Just leave them.""", pose="delighted")
    add("eaves_1", "Then the painter wanted one with him in it, on his own phone, so she took that as well." if ning
        else """
        I took three. He looked very worried in the first two. In the last one he'd forgotten about me, and he was just looking at the light.""")
    add("eaves_2", "Me: There goes our bus.")
    add("eaves_3", """
        Friend: I know. Sorry.
        Me: No, it's fine.
        She looked at the pictures the whole time we were waiting. Behind her he'd already done the first character.""" if ning else """
        Friend: That's all right. …Oh. They wrote back.
        Me: Already? What does it say?
        Friend: It's a number. It just says, this is your number.
        Friend: It means they've got it, though.""")
    add("eaves_4", """
        I sent Xia the time of the next bus.
        She sent me back a photo of an empty wall.""")
    add("eaves_5", """
        Xia: You two are hanging that bit.
        Me: Okay. That's fair.""", "venue")
    add("bus", """
        Friend: Come on, we'll miss it!
        Me: What about your sign?
        Friend: It's fine. I can see it from here.
        She got the seat by the window, and she watched it until we'd gone round the corner.
        I should have said, let's get the next one. It was only half an hour.""" if ning else """
        Friend: That's ours.
        Friend: You did see it say “sent”, didn't you?
        Me: I saw it. It was green.""", pose="amused")
    add("ticket_1", """
        We sat right at the back, with the umbrella down by my feet.
        After a while the man next to me lifted up his shoe and looked at it. The umbrella had been dripping into it the whole time.""")
    add("ticket_2", "Me: {对不起！|Duì bu qǐ!|I'm so sorry!}")
    add("ticket_3", """
        He said it was only water, and he moved his foot over to the other side.
        Friend: Have you got a pen? I want to draw them while I can still see them.""" if ning else """
        He said it was only water, and he moved his foot over to the other side.
        Friend: They've sent me a number. Have you got a pen? In case my phone dies.""")
    add("ticket_4", """
        All I had to write on was my bus ticket.
        """ + ("""She drew the two characters on the back, and the dot. The bus kept turning corners, so they came out a bit wobbly.
        Friend: The dot's good."""
               if ning else """He copied the number onto the back. The bus kept turning corners, so he did it again underneath, to be sure.
        Friend: Is that a one or a seven?
        Me: I don't know. You wrote it."""))
    add("ticket_5", """
        Xia: You're early! I haven't cleared the wall yet!
        Me: We can go away again.
        Xia: No, no! Take your coats off.""")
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
        Xia: One's fine! Yesterday I had none.
        Musician: ……The other one needs a week.""")
    add("audition_1", """
        The owner of the bar went out onto the pavement to see how the poster looked from there.
        He read it from top to bottom with his hands behind his back. Then he went back to the top.""")
    add("audition_2", "Xia: Why's he reading it again?")
    add("audition_3", "Me: Maybe he likes it.")
    add("audition_4", """
        Owner: It says it's free.
        Xia: It is free.
        Owner: You didn't tell me it was free.
        Xia: I did! I told you on the phone, and you said “fine”.
        Owner: I say “fine” to everybody. …Who's playing?""")
    add("audition_5", """
        Musician: Me. Could we keep that window shut? You can hear the buses.
        Owner: It doesn't open.
        Musician: Good.""" if tong else """
        Musician: Me. Is that fridge going to be on in the evening?
        Owner: It's got the beer in it.
        Musician: ……Okay.""")
    add("audition_6", """
        She'd put a star on Xia's plan, to show where she wanted to sit.
        Xia: That's the cloakroom.
        Musician: It's the quietest bit.
        Xia: But nobody will see you!
        Musician: No.""" if tong else """
        He walked up and down, clapping his hands every couple of steps.
        Owner: What's he doing?
        Me: I think he's listening to the room.
        The owner listened to it as well for a while, and then he went and switched the fan off.""")
    add("audition_7", """
        Xia: Okay. Come and play for us next week, same time. Bring both songs.
        Musician: The other one isn't…
        Xia: Bring what there is of it.""")
    add("loan", "Friend: Take the umbrella! I've got a hood. Just give it back when we open." if ning else """
        Friend: You should take the umbrella. I live closer.
        Me: Are you sure?
        Friend: Yes.
        He doesn't live closer. I looked it up afterwards.""")
    story.scene = "studio"
    add("ring", """
        I was just getting my wet socks off when Yue rang.
        Yue: Xia says you got there! She says you found a copy shop on your own!""", pose="think")
    add("need", """
        Me: I asked somebody. I nearly rang you.
        Yue: You can always ring me.
        Me: You were teaching.
        Yue: Oh. Yes. I wouldn't have picked up.
        Yue: Was it expensive?
        Me: No, not really.""")
    add("pages", "Yue: How much would it be for, um. A hundred pages?", pose="wry")
    add("hundred_1", "Me: A hundred? Single-sided or double?")
    add("hundred_2", "Yue: I don't know. Does that matter?", pose="surprise")
    add("hundred_3", """
        Me: I think so. I could go back and ask them tomorrow.
        Yue: No, no, no. It's not urgent.""")
    add("hundred_4", "Yue: It's not really anything.", pose="laugh")
    add("hundred_5", """
        Me: Is it for our lessons?
        I was a bit worried that it was for our lessons.""")
    add("hundred_6", """
        Yue: No! No. It's mine.
        Yue: There's one page I might want to… no. Never mind.
        Yue: I've got to go, there's somebody at the door. Dry your hair!""", pose="think")
    add("hundred_7", """
        I hadn't heard a door.
        After that it said she was typing, for a really long time. In the end she just sent me a picture of the rain on her window.
        I sent her one of mine.""")
    add("end", """
        The umbrella was dry by the morning. I folded it up and put it next to the door so I'd remember to give it back.
        It got cold that week, but it didn't rain again.""")
