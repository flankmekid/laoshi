"""Winter chapters. Node names and choice order are persistent save data."""


def first_cold_morning(story, at):
    add, check, ning, shop, choices = story.add, story.check, at.ning, at.shop, at.choices
    story.scene = "studio"
    add("start", "Xia: Are you inside yet?", card="08:16 · Saturday|Jazz bar|Yesterday’s voice message", cue="letter")
    add("kettle_1", """
        I was in my pyjamas, waiting for the kettle.
        I thought it was nice of her to ask.""")
    add("kettle_2", "Me: Yes! It's freezing out there.")
    add("kettle_3", """
        Xia: Oh, good. So the code worked.
        Me: What code?
        Xia: ……
        Xia: The code for the bar. I sent it to you yesterday.""")
    add("kettle_4", """
        I scrolled up. She had. It was a voice message, eleven seconds long.
        I'd listened to the beginning again and again, because there was a street number in it and I wanted to get it without looking it up. And I did get it. I'd been so pleased with myself that I never really listened to the rest.
        I listened to the rest.""")
    add("kettle_5", "Xia: …and that's the code for the side door, the street number, twice. And don't forget…")
    check("time", "Xia: {九点前要摆好。|Jiǔ diǎn qián yào bǎi hǎo.|Everything has to be set up before nine.}",
          "Finish by nine", "Arrive at nine", """
        That was what I'd told everybody last night. I played it again.
        {前|Qián|Before}. {摆好|Bǎi hǎo|Set up}. Oh no.""", reverse=True)
    add("time_ok", """
        Before nine. I'd told everybody to meet at nine.
        Me: Xia, I'm so sorry. I got it wrong. I'm still at home.
        Xia: ……
        Xia: Okay.
        Xia: No, it's okay. How fast can you get there?""")
    add("repair", """
        My message was still at the top of the group. “See you all at nine!”
        Three people had put a thumbs-up on it. I felt sick.""",
        [["Correct the time in the group", "group"], ["Call your volunteer first", "direct"]])
    add("group", """
        Me: {我把时间弄错了。九点前要摆好。|Wǒ bǎ shí jiān nòng cuò le. Jiǔ diǎn qián yào bǎi hǎo.|I got the time wrong. We have to be set up before nine.}
        I sent it before I could think of a way to make it sound better.""", "breakfast")
    add("direct", "Me: {你在哪儿？我把时间弄错了。|Nǐ zài nǎr? Wǒ bǎ shí jiān nòng cuò le.|Where are you? I got the time wrong.}")
    add("breakfast", """
        Friend: I'm at the buns! I've been in the queue since eight!
        Friend: There's one vegetable one left, and there's a man in front of me. Do you want it if I can get it?""" if ning else """
        Friend: I'm buying buns. I've been here since eight.
        Me: You didn't have to be there that early.
        Friend: I like to be early.
        Friend: There's one vegetable one left. Do you want it?""")
    add("repair_1", "Me: Yes please. Can you meet me at the frames? I've still got your umbrella, too.")
    add("repair_2", """
        Friend: You've got it? I thought I left it on the bus!
        Me: You lent it to me.
        Friend: Oh, good!""" if ning else """
        Friend: Oh.
        Friend: I asked about it at the lost property office.
        Me: You lent it to me.
        Friend: …Yes. I remember now.""", pose="amused")
    add("repair_3", """
        I got dressed, and I made a flask of tea, and I was halfway down the stairs before I remembered the tea. I didn't go back for it.""")
    add("code", """
        Xia: It's the street number, twice. And there's a coat on the back of the door, if you're cold.
        Me: Okay. I'm really sorry.
        Xia: I know. Go.""")
    story.scene = "printshop" if shop else "passage"
    add("frames", """
        The frames were at the print shop. The owner already had his cart out for me.
        Print shop owner: You're the new student! Do you need the map?
        Me: No, I'm okay now. Thank you.
        The NEW STUDENTS arrow was still up on his wall.""" if shop else """
        The frames were at the far end of the bicycle passage.
        I ducked under the bell on the way in. I'd hit my head on it in September, and I hadn't had to think about it since.""")
    if shop:
        add("arrow", "Print shop owner: You know where the side door is?")
        add("know", "Me: Yeah. I'm meant to be in it already.")
        add("cart", """
            Print shop owner: Mind the left wheel. It pulls.
            Me: Okay. Thanks!
            It pulled all the way there.""")
    else:
        add("bell", """
            A woman was coming the other way with a bike. I held the bell up for her, and she stopped and held it up for me, so for a moment neither of us could move.""")
        add("bellreply", "Me: {您先走。|Nín xiān zǒu.|After you.}")
        add("thanks", """
            She laughed and went first. Then she put a brick in the far door for me, so that I could get the frames out.""")
    add("shortcut_1", """
        The first frame was so cold that it hurt my hands, and I couldn't see over the top of it.
        Me: Hello? Is that you?""")
    add("buns", """
        Friend: It's me! Give me that end. I can't feel my hands.
        Me: I can't feel mine either.""" if ning else """
        Friend: It's me. Could you put my breakfast in my pocket?
        Me: This one?
        Friend: The other one. That one's got screws in it.""", pose="concerned")
    story.scene = "bar"
    add("return", """
        It took us three tries to get the door open. You had to wait a second between the two numbers.
        """ + ("""There were gaps marked on the wall, and one of them just said OURS. That was the piece we'd promised her, the day it rained.""" if "picture" in choices["a06"]
        else "The plan was taped to the door. It had looked a lot easier when we'd tried it out the other day.") + """
        I gave the umbrella back. It was twenty-five past eight.
        We had thirty-five minutes. We should have had an hour and a half.""")
    add("layout_1", "Friend: This can't be right. Half my signs are going to go round the corner!" if ning
        else "Friend: Can we check the order? If they're the wrong way round he'll be going backwards.")
    add("layout_2", """
        Me: Hang on. How many frames have we got?
        Friend: Eighteen.
        Me: I've got twelve hooks.
        We both counted them again, as if there might be more the second time. There was a pack of menu holders under the till, and that was all.""")
    add("layout_3", "Me: Xia? I think we're six hooks short.")
    add("layout_4", "Xia: No, you've got them. They're in my coat.")
    add("layout_5", "Me: Which coat?")
    add("layout_6", "Xia: The green one. It's on the back of my chair.")
    add("layout_7", "Me: There's nothing on the chairs.")
    add("layout_8", """
        Xia: No, not there, on my chair, at…
        Xia: ……
        Xia: Oh no. I'm looking at them.""")
    add("layout_9", """
        Nobody said anything for a second. Then Xia started laughing, and she couldn't stop, and we had to put her on speaker and wait.
        I felt a lot better after that. I know it isn't very nice.
        It was freezing in there, so I put on the coat from the back of the door. It was enormous. I couldn't find my hands.""")
    check("coat", "Me: {袖子太长了。|Xiù zi tài cháng le.|The sleeves are too long.}", "Roll them up", "Button the coat", """
        I did up the buttons. That didn't help.
        Friend: No, your {袖子|Xiù zi|Sleeves}. Give me your arm.""")
    add("coat_ok", """
        We had to roll them up about four times.
        Xia: Okay. I'm getting dressed. He wants the floor clear by nine, so that he can polish it. What's still on the floor?""")
    add("all", "Me: Um. All of it.")
    add("plan", """
        Xia: Okay. Do the ones with glass first. And the other six… I don't know. You decide.
        Me: Us?
        Xia: You're there and I'm not! Anything's fine! I'm putting my shoes on!""",
        [["Hang six prints and rack the rest", "rack"], ["Use the menu holders", "tables"]])
    add("rack", "Friend: Like postcards! So people can pick them up! I always want to pick them up." if ning else """
        Friend: Then people can pick them up and look. I like that.
        Friend: Could I have one, if there are any left over?""")
    add("wall_1", """
        We laid the photos out on the floor and walked round them.
        It should have been quick. But there were only twelve places on the wall, and it turned out that we both had a lot of opinions.""")
    add("wall_2", """
        Friend: We have to have the one with the nail. My aunt's coming!
        Me: Okay. The nail's in.""" if ning else """
        Friend: I'd like that one. Where he's stopped at the light.
        Me: Why that one?
        Friend: It's the only one where you can see his face.""")
    add("wall_3", "Me: I like the one with the dog.")
    add("wall_4", """
        Friend: Everybody likes the one with the dog. If the dog's on the wall, nobody's going to look at the other ones. Put it at the front of the rack.
        Me: But then nobody's going to look at the wall.
        Friend: They'll look at the dog, and then they'll look up.""", pose="amused")
    add("wall_5", """
        We changed our minds twice, and then there were ten minutes left, so we stopped changing our minds.
        Me: It looks good, doesn't it?
        Friend: Yeah. It really does.""", "frame")
    add("tables", """
        Friend: One on every table! And we could change them during the set, so that everybody sees all of them!
        Me: Who's going to change them?
        Friend: …You?""" if ning else """
        Friend: Then we could use the whole series.
        Friend: Somebody would have to change them over, though. Between the songs.
        Me: I can do that.
        Friend: It's a lot of tables.""")
    add("menu_1", """
        We'd done about half the tables when a man came in and asked how much a coffee was.
        The price was behind one of our photos.""")
    add("menu_2", "Me: Oh, sorry. We could put the prices on the back.")
    add("menu_3", "Owner: That is the back.")
    add("menu_4", """
        Me: Oh. So this is the…
        Owner: That's the front.
        Me: Right. Sorry.""")
    add("menu_5", "Friend: If I cut the white bits off, they'll both fit. Has anybody got scissors?", pose="proud")
    add("menu_6", """
        Owner: Not my menus.
        He went and found us a pile of old ones, and we cut those up.""")
    check("frame", """
        Xia rang again at ten to nine. She was running, and I could only hear about half of it.
        Xia: {这张放在窗边。|Zhè zhāng fàng zài chuāng biān.|Put this one by the window.}""", "By the window", "By the door", """
        I'd already carried it over to the door.
        {窗|Chuāng|Window}. {门|Mén|Door}. I turned round and carried it back.""", reverse=True)
    add("frame_ok", """
        At nine exactly the owner came in with a floor polisher. There was nothing on the floor.
        I took a photo of it and sent it to Xia. It was just a floor, but I was really proud of it.
        Xia: You did it!! I'm two streets away!""")
    add("floor_1", "Owner: {抬脚。|Tái jiǎo.|Feet up.}")
    add("floor_2", """
        We sat up on the bar with our feet in the air while he went round underneath us.
        It was very loud, and it took a long time, and there was nothing we were supposed to be doing. I could have gone to sleep.""")
    add("floor_3", "Friend: You never ate your bun.")
    add("floor_4", "Me: I thought you'd eaten it.")
    add("floor_5", """
        It was on top of the seating plan, and it had gone completely cold. I broke it in half, and we ate it and looked at the wall.""")
    add("floor_6", "Friend: You can read my signs from here." if ning else "Friend: You can see him from here. The cyclist.")
    add("floor_7", """
        Me: That chair must be the best one, then. The one by the pillar.
        Friend: Xia should have it.
        Me: Yeah.""")
    add("floor_8", """
        The bun had left a greasy mark on the plan, right about there. So I drew a star over it and sent her a picture.""")
    add("grease", "Xia: That's grease.")
    add("end", """
        Me: That's your seat. We're saving it for you.
        Xia: Oh.
        Xia: I never get a seat. I'm always carrying something.
        Me: Well, you've got one now.
        Xia: Okay. I'm nearly there.""")


def window_seat(story, at):
    add, check, ning, tong, lake = story.add, story.check, at.ning, at.tong, at.lake
    choices, visited = at.choices, at.visited
    racked, carried, plain = "rack" in choices["w01"], "carry" in choices["a04"], "plain" in choices["a04"]
    story.scene = "bar"
    add("start", """
        The seat we'd saved for Xia turned out to be facing the wall.
        Me: The plan didn't say which way the chairs go.
        Xia: No, it's lovely. I like that wall.
        Me: I'll turn it round.
        So we turned it round. When we came back a few minutes later, somebody had put a bag on it.""")
    add("doors_1", "Xia: Has anybody seen my tape? The yellow one?")
    add("doors_2", "Me: It's on your wrist.")
    add("doors_3", "Xia: That one's for the cables. The yellow one's for the floor.")
    add("doors_4", """
        She went off to look for it. There were twenty minutes to go, and everybody had a job except me.
        I'd asked them all if they needed anything. I'd asked some of them twice.
        A couple came in out of the cold and looked round at the ladders.
        Guest: Are you open?""")
    add("doors_5", "Owner: Not yet. You can sit down, if you're quiet.")
    add("doors_6", """
        They sat right at the back.
        The woman got a sweet out of her bag and started to unwrap it very slowly, so that it wouldn't make a noise. It came out of both speakers.""")
    add("doors_7", """
        Musician: ……Oh. That mic's on.
        Guest: Sorry!
        Musician: No, that's good. I didn't know.""")
    add("doors_8", "Yue: Hi! I've brought the extension lead! Have you tested it with anything?", pose="welcome")
    add("doors_9", """
        Me: I've still got that recording on my phone. From our first Saturday.
        Yue: Oh, play that!""")
    add("test", ("It was the saxophone from the lake, going up for that note and missing it." if lake
        else "It was the noodle shop, with all the bowls crashing about.") + """
        It sounded much better than it did on my phone. Everybody stopped what they were doing and listened.
        And then, very loudly, from both sides…""")
    add("clip", "Yue: {开始录了吗？|Kāi shǐ lù le ma?|Is it recording?}", pose="surprise")
    add("cut", """
        Yue: You said you'd cut that!
        Me: I forgot.
        I hadn't forgotten. I liked that bit.""", pose="wry")
    add("guest_1", "Yue: Well, at least nobody's here yet.", pose="tease")
    add("guest_2", "Me: There's a couple at the back.")
    add("guest_3", """
        The woman with the sweets waved at us.
        Yue: …Hello!""")
    if racked:
        add("rack_guest", "Guest: Excuse me, are we allowed to take these out?")
        add("rack_help", "Me: Yes, please do! You can take them back to your seat.")
        add("rack_dog", """
            Guest: Oh! That's our dog!
            She showed me a picture on her phone, and it was. It was the same dog on the same step.
            Me: Wait there. I'll get the photographer.""")
    else:
        add("menu_guest", "Guest: Do you change these for every course?")
        add("menu_help", """
            Me: Every song. I'll turn mine over, and then you turn yours.
            Guest: Every song. Okay.""")
        add("menu_dog", """
            Guest: What if I like this one?
            Me: Then you can keep that one.
            Guest: I'll see what the next one is first.""")
    add("display", ("A man had taken three of the prints over to the light to look at them." if racked
                    else "I went round all the tables once, to see how long it would take. It took most of a song.") + ("""
        Friend: He's got them in the wrong order. The street goes the other way. It's fine. I'm not going to say anything.
        She lasted about a minute, and then she went over and told him.""" if ning else """
        Friend: I don't think anybody's noticed that it's always the same man.
        Me: I could tell them.
        Friend: No. I want to see if they do."""))
    add("favor", """
        Musician: Do you still have that thing? For the back?
        Me: Yes!
        I'd been carrying it around all evening, hoping that somebody would ask.
        Musician: I'd like to try it now. If you're not busy.
        I wasn't busy.""" if carried else """
        Musician: Could you stand as far away as you did in the courtyard? About that far.
        Me: And I tell you if I can hear it. Okay.
        Musician: Please. Thank you.""")
    if carried:
        signal = ("a crossed-out onion" if plain else "an onion") if tong else "a receipt so old the ink had gone"
        add("signal_test", f"""
            I went right to the back wall and held up {signal}.
            Me: Can you see it?""")
        add("visible", f"""
            Musician: {{我看得见！|Wǒ kàn de jiàn!|I can see it!}}
            Me: Good! If I wave it, I can't hear you!
            Musician: What?""")
        add("quiet_1", """
            The woman next to me offered me one of her sweets. I put it in my pocket for later, because of the noise.""")
    else:
        add("quiet_1", """
            It was a lot further than it had been in the courtyard.
            I ended up next to the woman with the sweets, and she gave me one. I put it in my pocket for later, because of the noise.""")
    add("quiet_2", "Musician: {准备好了吗？|Zhǔn bèi hǎo le ma?|Ready?}")
    add("quiet_3", "Me: {开始吧。|Kāi shǐ ba.|Go ahead.}")
    add("quiet_4", """
        It was a song about a night bus.
        There's somebody on it, nearly asleep, and they see a person they used to know, outside, on the pavement. And they get up to ring the bell.
        I really wanted to know if the bus stopped. But after that there was only the guitar.""")
    add("listen_again", """
        Then the guitar stopped as well.
        I didn't know if that was the end, or if something had gone wrong. I looked at the woman with the sweets, and she didn't know either.""",
        [["Ask for the last eight bars again", "bars"], ["Ask if the mic cut out", "cable"]])
    add("bars", "Me: {结尾能再弹一次吗？|Jié wěi néng zài tán yí cì ma?|Could you play the ending again?}", "again")
    add("cable", """
        Me: Is the microphone still on?
        Musician: ……Yes. It's on.""")
    add("again", """
        We went back eight bars and did it again.
        The words stopped in the same place.""")
    check("sound", "Me: {最后一句听不清。|Zuì hòu yí jù tīng bu qīng.|I can't hear the last line clearly.}",
          "Check the ending", "Restart the first verse", """
        Musician: From the beginning?
        Me: No, no. Just the {最后一句|Zuì hòu yí jù|Last line}.""", reverse=True)
    add("sound_ok", """
        We did it one more time, and I closed my eyes so that I could listen properly.
        I could hear a breath, where the last line should have been. It was the kind you take right before you sing something. And then it was only the guitar again.
        Me: Are you all right?""")
    if tong:
        add("stop", """
            Musician: There is a last line.
            Me: Okay.
            Musician: I've written it down. It isn't that I haven't got one.""")
        add("fold", """
            She got the sketchbook out and opened it to show me. It was right down in the fold, in very small writing.
            I didn't read it. I thought I'd better wait until she said I could, and she didn't say it.
            Musician: I sang it once, in my room. It was fine in my room.
            Musician: I don't think I can do it in front of all these people.""")
    else:
        add("stop", """
            Musician: That recording Xia sent round. It stops there too.
            Me: I thought that was how it ended.
            Musician: Everybody did. So I left it.""")
        add("fold", """
            Musician: There were forty more seconds. I took them out.
            Me: Weren't they any good?
            Musician: They were all right.
            Musician: They're about somebody, that's all. And there are going to be people sitting there eating peanuts.""")
    add("fault_1", "Me: I can talk to Xia for you, if you want.")
    add("fault_2", """
        Musician: No. I should do it.
        Musician: Could you stay here, though?""")
    add("fault_3", """
        So I stayed.
        Xia came over with strips of yellow tape all down one sleeve. She'd found it.
        Xia: Tell me it's just the mic.""")
    add("fault_4", "Musician: {今晚这首歌我唱不完。|Jīn wǎn zhè shǒu gē wǒ chàng bu wán.|I can't finish this song tonight.}")
    add("fault_5", "Xia: But you did the whole thing at the audition.")
    add("fault_6", "Musician: I did the first verse twice. You were arguing with the owner." if tong
        else "Musician: That was the short one. I didn't tell you there was a long one.")
    add("fault_7", "Xia: Oh.")
    add("fault_8", """
        She had the programs under her arm, a big pile of them. She turned them round, so that we couldn't see the front.
        Me: What does it say on the front?""")
    add("program", """
        Xia: It says “premiere”.
        Xia: It says “full song”. In quite big letters.""", card="Tonight|Premiere · Full song|30 copies")
    add("decide_1", """
        Xia: No, it's okay. I can change it. I've got a pen, I'll do them all by hand.
        Xia: Some people have got one already. I'll just go and ask for them back.""")
    add("decide_2", "Musician: Can I see one?")
    add("decide_3", """
        Xia handed one over.
        Musician: ……It's got my name on it.
        Xia: I'm sorry. I should've asked.
        Musician: No. It looks nice.""")
    add("decide_4", """
        Musician: I do want them to hear the bit where the bus goes past.
        Musician: The tune does something there. I didn't plan it. It just does it.""")
    add("decide_5", "Me: Where it goes up, the second time.")
    add("decide_6", """
        Musician: Yes! That bit.
        Musician: ……I could do just that bit.""")
    add("offer", """
        They both looked at me.
        I'd been hoping for something to do all evening. Now there was something, and I wished that they'd ask somebody else. I don't even play anything.
        But I did have an idea.""",
        [["Let the guitar finish it?", "repeat"], ["Headphones here, a different song on stage?", "headphones"]])
    add("repeat", """
        Musician: Without the words.
        Musician: ……I could hum it. Just once, and then the guitar does it.
        Me: Would that be enough?
        Musician: I think so. It'd still be in there.""" if tong else """
        Musician: Just the guitar.
        Musician: ……If I had four bars. I could look at my hands for four bars, and then come back in for the end.
        Me: And that'd be okay?
        Musician: I think so. Yes.""",
        card="Program correction|𝄆 Repeat 𝄇|Pencil on paper")
    add("repeatmark_1", """
        I tried to draw the repeat sign on the program, and I put it in the wrong place.
        Musician: Um. Nearly.""")
    add("repeatmark_2", "Musician: Here. I need one more bar to get back in.")
    add("repeatmark_3", "Me: Is there anything else I can do?")
    add("repeatmark_4", """
        Musician: Leave the last picture up, so I've got something to look at.
        Musician: It doesn't matter which one it is. Just don't change it.
        Me: I won't touch it.""" if not racked
        else """
        Musician: Could you put the last picture on the windowsill? So I've got something to look at.
        Me: Okay. When?
        Musician: When it goes up.""", "ask")
    add("headphones", """
        Musician: So if somebody wanted to, they could go and listen to it on their own.
        Musician: I'd like that better, I think. And I'll do the other song up here.
        Xia: You've got another song!
        Musician: It's the one that's finished.""")
    add("phones_1", """
        The headphones only worked on one side.
        I followed the cable under two tables on my hands and knees, and it turned out the plug was halfway out. I was very happy to have found something I could fix.""")
    add("phones_2", "Guest: Is it all right to listen to this?")
    add("phones_3", "Musician: Yes. It just stops, though. It isn't finished.")
    add("phones_4", "Guest: Oh, that's a shame. Will you finish it?")
    add("phones_5", """
        Musician: ……I don't know. I think so.
        Guest: I'll come back, then.""")
    add("ask", "Me: {可以录音吗？|Kě yǐ lù yīn ma?|May I record?}")
    check("permission", "Musician: " + ("{只录观众入座的声音。|Zhǐ lù guān zhòng rù zuò de shēng yīn.|Only the sound of people sitting down.}" if tong
                                       else "{只录开场白。|Zhǐ lù kāi chǎng bái.|Only the introduction.}"),
          "Room sound only" if tong else "Introduction only", "Record the whole set", """
        My finger was already on the button. I got a look.
        {只|Zhǐ|Only}. I took my finger off again.""", reverse=True)
    add("permission_ok", """
        So I recorded people coming in and sitting down, and Xia asking somebody something, and then I put it away.
        The lights went down.
        """ + ("""The guitar started. I knew the song by now. I knew exactly where it was going to stop, and I was nervous anyway.""" if "repeat" in visited
               else "It wasn't the bus song. It was a quick one, and I hadn't heard it before.") + """
        Right in the quietest part, a real bus stopped outside and let its brakes go.
        """ + (f"{at.musician} looked straight at me, and I nearly laughed."))
    if "repeat" in visited:
        add("signal", """
            Then we got to the second time round.
            """ + ("""I put the last picture on the windowsill. My hand was shaking a bit, and I only had to carry a picture.""" if racked
                   else "I left the last picture where it was, and kept a finger on it so that nobody would turn it over."))
        add("ending", """
            She hummed it. She had her eyes shut, and it was only one line.
            Then the guitar played it back.
            I still don't know what the words are. She's never told me, and I've never asked.""" if tong else """
            He stopped singing, and I could see him counting with his foot. One, two, three, four.
            The guitar was so quiet that you could hear his sleeve moving.
            Then he came back in for the end. When it was over he breathed out, and you could hear that as well.""")
    else:
        add("signal", """
            At the table with the headphones, a girl took them off and put them on her father.
            She watched his face the whole time he was listening.""")
        add("ending", """
            When it was over he gave them back to her.
            Girl: Well?
            Man: It just stops.
            Girl: I know! I want to know if he got off!""")
    add("set_1", """
        There was an older woman at the back, looking at the photos of the signs. She got to the extra dot and started to laugh.""" if ning else """
        A boy was arguing with his sister about the photos of the crossing.
        Girl: It's the same man. Look at his bike.""")
    add("set_2", "Friend: That's my aunt! That's her! She's telling everybody that he sneezed!" if ning
        else "Friend: Nobody's asked me why I took the same picture six times.", pose="delighted")
    add("set_3", "Me: Did you want them to?" if not ning else "Me: Did he, though?")
    add("set_4", """
        Friend: He said it was a nail! I was there!
        Me: You were six.
        Friend: I was there!""" if ning else """
        Friend: I did at first.
        He was watching the boy and his sister. She'd got hold of his sleeve, and she was taking him through the pictures one at a time.
        Friend: It's all right, though. She's telling him.""")
    add("set_5", """
        At the end of the night the owner held the door open for the last few people, and the wind got in and blew the programs everywhere.
        Xia got down on the floor to pick them up.""")
    add("sorry", f"""
        {at.musician} was already down there. They picked up programs for a while without saying anything.
        Xia: The printer asked me if you'd said yes, and I said you had.
        Xia: He was about to close. I thought, I'll ask tomorrow, and then I didn't ask.
        Xia: I'm really sorry.""")
    add("answer", """
        Musician: ……
        Musician: Next time, show me before you print it.""" if tong else """
        Musician: ……
        Musician: I should've told you it wasn't finished.
        Xia: You did tell me. You said one of them was finished.
        Musician: Oh. Yes.""")
    add("apology_1", "Xia: From now on I'm going to ask first. About everything. What do I do with all these, though?")
    add("apology_2", """
        Musician: I'd like to keep one.
        Xia: But it's wrong.
        Musician: It's my first one.""")
    add("apology_3", """
        Friend: Can I have one as well?
        Xia: Have ten!""" if ning else """
        Haoran wanted a picture of everybody for the group, so we all stood in front of the wall.
        Friend: That's good. One more. Somebody blinked.""")
    add("apology_4", "Yue: I'm going your way! Do you want to walk?", pose="welcome")
    add("apology_5", "Me: Yeah. In a minute. I never got to sit in that chair.")
    add("apology_6", "Yue: Go on, then. There's a bag on it.", pose="wry")
    add("apology_7", """
        It had been there all night. Xia had stood up for the whole show because of it.
        I went to move it, and then I recognised the strap.
        I must have put it down for a second when I was turning the chair round.
        Me: …It's mine.""")
    add("end", """
        Me: Don't tell Xia.
        Yue: She asked everybody in the room about that bag.
        Me: I know. She asked me. I said it must be somebody's.
        I sat there for a bit with it on my knees. It really was a good seat.
        Yue: Ready?
        Me: Nearly.""")


def long_way_home(story, at):
    add, check, ning, choices, visited = story.add, story.check, at.ning, at.choices, at.visited
    bedside = "bedside" in choices["a02"]
    story.scene = "shop"
    add("start", """
        The shutter was already halfway down, so I had to duck to get in.
        It was late and I was tired, and I just wanted the same dinner I always had. I'd been having it about three times a week since September. I didn't even have to look for it any more.
        So I didn't look. I went to the shelf and picked it up, and it was washing powder.""")
    add("aisle_1", "Cashier: {吃的在那边。|Chī de zài nà biān.|Food's over there.}")
    add("aisle_2", "Me: It used to be here.")
    add("aisle_3", """
        Cashier: They moved everything round on Monday. You're the fifth one today.
        Cashier: You all go to the washing powder, and then you all stand there.""")
    add("aisle_4", """
        The food was at the back now, next to the freezers. All the packets were red and gold.
        I realised that I'd never learned what mine was called. I'd only ever known where it was.""")
    add("aisle_5", """
        There was one with a little red boat on it. One sail and three waves. That wasn't my dinner either.
        But I knew that boat. I stood there and tried to think where I knew it from.""")
    add("packet", """
        I took a picture and sent it to the group.
        Me: Does anyone know this boat?""")
    add("reply", "Friend: YES! …No. Wait. I'm asking my aunt." if ning else """
        Friend: I've got the same boat here.
        Me: Really? What is it?
        Friend: ……
        Friend: I think it's cat food.""", pose="concerned")
    add("packetback_1", "Me: {能看看背面吗？|Néng kàn kan bèi miàn ma?|Can I see the back?}")
    add("packetback_2", """
        I read the back of the one I was holding while I waited. It told me how to cook it for four people.""")
    add("packetback_3", """
        Friend: She says you'd have got one in your welcome bag! On your first night! But she says that boat makes about thirty different things.
        Me: Which one was in the bag?
        Friend: She doesn't know!""" if ning else """
        Friend: It's definitely cat food. I'm sorry.
        Me: That's okay.
        Friend: The cooking oil's got the same boat. And the soap. I think it's just a very big company.""")
    add("packetback_4", "Cashier: {我们要关门了。|Wǒ men yào guān mén le.|We're about to close.}")
    add("packetback_5", "Me: Sorry! Sorry. Just one more thing.")
    check("kind", """
        Me: {还有别的吗？|Hái yǒu bié de ma?|Do you have any other kinds?}
        She came out from behind the till to have a look.""", "Look at the alternatives", "Buy two of the same kind", """
        I didn't want two of this one. It wasn't even the right one.
        Me: {别的|Bié de|Other ones}. Um. With this boat?""")
    story.scene = "studio"
    add("kind_ok", """
        She didn't have it. I bought the thing that looked most like it, and I said sorry again, and went home.
        I was on the stairs when I remembered that I had a picture. I'd taken it on my first night here.
        """ + ("You could see the box and the bed and my toothbrush." if bedside else "You could see the window and the tree and two rackets.") + """
        And there was the packet, next to the rice, with its little boat. The corner with the name on it was folded under.""")
    add("unwrap_1", """
        I cooked the thing I'd bought and ate about half of it. There was nothing wrong with it.
        It just wasn't what I wanted. And now I knew what I wanted, and I didn't know what it was called.""")
    if bedside:
        add("angle", """
            I zoomed in as far as it would go. You could read the postcode on the box, but the packet was just a blur.""")
        add("label_reply", """
            There was one more picture from that night, but it was only the floor. I must have pressed the button when I hit my head.
            There was a bit of red in the corner of it. I looked at that bit of red for much too long.""")
    else:
        add("angle", """
            I zoomed in past the girl on the bench and the rackets.
            You could see my room reflected in the glass, and me, holding up my phone.""")
        add("label_reply", """
            The packet was in the reflection as well, the wrong way round.
            I went and held my phone up to the bathroom mirror, to turn it back. The corner was still folded. I don't know what I'd expected.""")
    add("unwrap_2", """
        I'd put my toothbrush on top of the wrapper, so I must have wanted to keep it.
        I'd only been here for three hours then. I didn't know where anything was, and I didn't know anybody. I'd sat on the bed and eaten rice with this stuff on it, and I remember thinking that it was going to be all right.
        And then I suppose I threw the wrapper away.""")
    add("miss", """
        The screen went dark, and I touched it to get the picture back.
        It was just seasoning. I knew that. I didn't know why I was this upset about it.""",
        [["I used to eat this with someone.", "message"], ["I miss buying dinner half asleep.", "solo"]])
    add("message", """
        It wasn't this one, but we had one a lot like it at home. We used to eat it at the kitchen table, late, out of the same bowl.
        I hadn't thought about that table for weeks. I'd been fine. I felt a bit guilty about how fine I'd been.
        I put the photo in a message. I couldn't think what to write with it.""", [["Send the photo", "sent"], ["Leave it in drafts", "draft"]])
    add("sent", """
        I sent it without writing anything.
        I turned my phone over, and then I turned it back. It was a while before I got an answer, and it was a photo of the inside of a cupboard.
        Message: I'll look properly tomorrow""")
    add("cupboard_1", "Message: Are you still up?")
    add("late", """
        It was nearly one in the morning.
        Me: Yeah""",
        [["Tell them about the show", "concert"], ["Say goodnight", "night"]])
    add("concert", """
        I told them about the show, and about Xia and her chair.
        Message: Who's Xia?
        So I had to explain Xia. And you can't really explain Xia without Yue, and then there was the song, and the bun, and the man with the floor polisher.
        It took ages. They kept writing “wait, who's that”.
        I hadn't realised there were so many people to explain.""", "last")
    add("night", """
        I said goodnight, and they said it back.
        They'd spelled it wrong, the way they always do. I kept looking at it.""")
    add("last", """
        I plugged my phone in and finished the rest of my dinner. It had gone cold, but I was hungry again.""", "rice")
    add("draft", "I closed it. It asked me if I wanted to save the draft, and I said yes.")
    add("unsent_1", """
        There were three more in there already. A street sign, a dog asleep in a bicycle basket, and a bowl of noodles from September.
        I'd meant to send all of those.""")
    add("unsent_2", """
        I nearly sent the dog. They'd have liked the dog.
        But then I'd have to explain why I hadn't written for so long, and the longer I left it, the more there was to explain. I'd do it tomorrow.
        I'd said that about the noodles as well.""", "rice")
    add("solo", """
        I used to come in after class half asleep and pick it up without even looking. I liked that. I hadn't noticed that I liked it until they moved it.
        It was the one place here where I never had to work out what I was going to say.
        On the other side of the wall my neighbour was washing up.""")
    add("pan_1", """
        It was the same every night. There'd be some scraping, and then the water, and then the lid going down.""")
    add("pan_2", "Clang.")
    add("pan_3", "Me: Night.")
    add("pan_4", """
        I'd never met my neighbour. I didn't even know their name. But if the lid was ever late, I noticed.
        I finished my dinner and did my own washing-up.""")
    story.scene = "stall"
    add("rice", """
        The next afternoon I took the picture to Grandma.
        Me: I'm trying to find out what this is.
        She held my phone a long way away from her face, and then quite close. It took me a moment to see that she was looking at the bowl.
        Grandma: That's from the residence office. I've got those.""")
    add("bowl_1", "Grandma: {碗底有个号码。|Wǎn dǐ yǒu ge hào mǎ.|There's a number on the bottom.}")
    add("bowl_2", "Me: I looked. It only says how to cook it.")
    add("bowl_3", "Grandma: {在碗上。|Zài wǎn shang.|On the BOWL.}")
    add("bowl_4", """
        She turned one of hers over to show me. There was a blue twelve on it.
        Me: Oh. I think mine's thirteen.
        Grandma: Thirteen!
        She started turning all the others over to check.""")
    add("bowl_5", "Grandma: {我买了一整箱。|Wǒ mǎi le yì zhěng xiāng.|I bought the whole box.}")
    add("bowl_6", """
        Me: It's not the bowl, though. It's the packet. The one with the boat.
        She looked at the boat. I could tell that she'd never seen it before in her life.""")
    add("bowl_7", "Grandma: {好吃吗？|Hǎo chī ma?|Was it good?}")
    add("bowl_8", "Me: {我觉得挺好吃的。|Wǒ jué de tǐng hǎo chī de.|I thought it was pretty good.}")
    add("bowl_9", """
        Grandma: Hm.
        She got up and started taking jars down from the shelf.
        Me: Oh, no, you don't have to…
        Grandma: Sit.""")
    add("taste", "Grandma: {什么味道？|Shén me wèi dao?|What did it taste like?}",
        [["A little sour", "sour"], ["A little spicy", "spicy"]])
    add("sour", "Me: {有点酸。|Yǒu diǎn suān.|A little sour.}")
    add("vinegar_1", "Grandma: {米醋吗？|Mǐ cù ma?|Rice vinegar?}")
    add("vinegar_2", "Me: Maybe. It made me go like this.")
    add("vinegar_3", """
        I made the face. She watched me very carefully.
        Then she mixed a bit of vinegar into some warm rice and gave it to me, and I made the face again.
        Grandma: Ah.""", "better")
    add("spicy", "Me: {有点辣。|Yǒu diǎn là.|A little spicy.}")
    add("oil_1", "Grandma: {这儿辣，还是这儿辣？|Zhèr là, hái shi zhèr là?|Hot here, or hot here?}")
    add("oil_2", """
        She pointed at her lips, and then at her throat.
        Me: Here. On my lips.
        She took a tiny bit of red oil off the top of one of the jars and mixed it into some warm rice.""")
    add("oil_3", """
        Me: That's it. That's the smell.
        I hadn't expected it to be so easy. My eyes had gone a bit funny, so I looked at the kettle for a while.
        Grandma looked at the kettle as well.""")
    add("better", """
        Me: It's really good.
        Me: It's… a bit too good. The real one was worse.""")
    add("worse", "Grandma: {差多少？|Chà duō shao?|How much worse?}")
    add("half", """
        I showed her with my fingers.
        Grandma: That much?
        Me: Sorry.
        She sighed, and tipped half of it back into the jar. I don't think she'd ever had to make something worse before. She really didn't like it.""")
    add("card_1", "Grandma: {帮我写下来。|Bāng wǒ xiě xià lái.|Write it down for me.}")
    add("card_2", "Me: But you've only just made it up.")
    add("card_3", "Grandma: {到了星期四我就忘了。|Dào le xīng qī sì wǒ jiù wàng le.|By Thursday I'll have forgotten.}")
    add("card_4", """
        I didn't believe that. She still knew what Auntie Fang owed her from last spring.
        But she'd already torn the back off a score sheet and found me a pen, so I wrote it down.""")
    add("card_5", "Grandma: {少了一步。|Shǎo le yí bù.|You've missed a step.}")
    check("recipe", "Grandma: {先热饭，再拌。|Xiān rè fàn, zài bàn.|First heat the rice, then mix.}", "Heat, then mix", "Mix, then heat", """
        She put her finger on what I'd written and moved it up a line.
        Me: Oh. {先|Xiān|First} this, {再|Zài|Then} this?
        Grandma: Mm.""", reverse=True)
    add("recipe_ok", """
        She took the pen and wrote the last line herself.
        Me: What does that say?
        Grandma: That's for me.""",
        card="Card night rice|Heat · Mix|Half the " + ("vinegar" if "sour" in visited else "chili oil"))
    story.scene = "studio"
    add("home", """
        When I got home there was another message. They'd looked properly, and the cupboard was empty.
        So I sent them a picture of the recipe.
        Message: Is that your handwriting?
        Me: Most of it
        Message: It's got neat""" if "sent" in visited else """
        I went past the shop on the way home, and I took a photo of the new shelf so that I'd know where to go next time.""")
    add("second_1", """
        I made it on my own that night, and it wasn't quite right. It needed a bit more of something, or a bit less of something. I'd have to make it again to find out.
        I ate all of it, though.""")
    add("second_2", """
        Then I took another picture of my room, from the door this time.
        There was washing on the chair and there were books everywhere. In the first one it could have been anybody's room.""")
    add("end", """
        Yue: Could you come a bit later on Saturday? There's something wrong with my printer.
        Yue: Can you hear that?
        Me: What is it?
        Yue: That's the printer.""", pose="concern")


def things_left_unsaid(story, at):
    add, check = story.add, story.check
    story.scene = "study"
    add("start", """
        When I came in, Yue was pulling a sheet of paper out of the printer, and the printer was pulling it back in.
        Yue: Hi! Sorry! Just a second!
        I could see the number at the bottom of the page. It was ninety-seven.""")
    add("paperjam_1", "Me: I can pull it, if you want.")
    add("paperjam_2", """
        Yue: No, don't pull it. If you pull it, it holds on. You have to wait until it isn't thinking about it.""", pose="concern")
    add("paperjam_3", """
        So we stood there and tried not to look at it.
        In the end it let go. Yue flattened the page out on her knee and put it on a big pile under the desk, face down.""")
    add("paperjam_4", "Me: You could've gone to the copy shop.")
    add("paperjam_5", "Yue: I know.", pose="wry")
    add("paperjam_6", "Me: I went back and asked him. I sent you a message.")
    add("price", "Me: Double-sided's cheaper.")
    add("privacy", """
        Yue: I saw. Thank you. I was going to go. I had my coat on and everything.
        Yue: It's just that he reads things. While they're printing. He stands there and he reads them.""", pose="wry")
    add("ink_1", """
        Me: You've got some ink on your face.
        Yue: Where?
        I pointed at my own cheek to show her, and she rubbed the wrong side.""")
    add("ink", "Me: {另一边。|Lìng yì biān.|The other side.}")
    add("ink_2", """
        Yue: Better?
        It was quite a lot worse. But then her phone started ringing, so I didn't say.""", pose="laugh")
    add("ink_3", """
        A picture came up on the screen. It was two women in front of a whiteboard, and one of them was Yue.
        She looked younger, and very tired, and really happy.""")
    add("call", """
        Yue: That's Camille. From my old job, in Lyon.
        Yue: Do you mind if I…""", [["Go ahead", "phone"], ["Can we start first?", "later"]])
    add("phone", """
        She took it out into the corridor and shut the door.
        I tried not to listen. It was all in French, anyway.
        When she came back in she sat down and opened her calendar.
        Yue: Sorry. Sorry about that.""", "term")
    add("later", """
        Yue: Yes! Of course. It's your lesson.
        She turned the phone over. It rang again a few minutes later, and we both pretended that it hadn't.
        In the break she went out into the corridor and called back.
        Yue: Sorry about that.""")
    check("term", "Yue: {下学期周六有课。|Xià xué qī zhōu liù yǒu kè.|Next term there are classes on Saturdays.}",
          "Check next term", "Cancel this Saturday", """
        I already had my pen out to cross this Saturday off. I felt awful.
        Yue: No, no! Not today! {下学期|Xià xué qī|Next term}.""", reverse=True)
    add("term_ok", """
        Me: Whose classes?
        Yue: Hm? Oh. It's… I'll tell you. In a minute.
        She still had that block on her calendar that said WRITING. She moved it up a day, and then down a day, and then she put it back where it had been and shut the calendar.
        Yue: Okay! Lesson.
        She tore a strip off the bottom of page ninety-seven and gave it to me to write on.""")
    add("grammar_1", "Yue: “She gave him yesterday's newspaper.” Who bought it?", pose="explain")
    add("grammar_2", "Me: She did.")
    add("grammar_3", "Yue: How do you know?", pose="think")
    add("grammar_4", "Me: Because she's the one who… no. I don't. It doesn't say.")
    add("grammar_5", "Yue: Good! It doesn't say. In the summer you'd have kept guessing until I nodded.", pose="proud")
    add("grammar_6", "Me: You never nodded. You just looked at me.")
    add("grammar_7", """
        Yue: I was giving you time to think!
        Me: It was scary.
        Yue: Was it? I thought I looked encouraging.""", pose="tease")
    add("grammar_8", """
        I turned the strip over to write on the back. There was something printed there already.
        It didn't look like an exercise.""")
    add("strip", """
        “At the station she pretended to read the paper. Every time she turned a page, the man in the kiosk looked up.”
        I read it again.""")
    add("steal", "Me: Did she steal it?")
    add("paper", """
        Yue: Steal what?
        Yue: Oh. Oh, no, you weren't supposed to get that side.
        She held her hand out for it. I gave it back, and she read it herself, and then she didn't put it away.
        Yue: No. She bought it. She bought it yesterday, and he knows she did.""", pose="surprise")
    add("kioskdetail_1", "Me: So why's she still there?")
    add("kioskdetail_2", """
        I wasn't being polite. I just wanted to know.
        Yue looked at me for a bit.
        Yue: Do you want to hear some of it?
        Me: Yes. Please.
        She got the pile out from under the desk, and she brought her chair round to my side, and then she didn't start.""")
    add("kioskdetail_3", """
        Yue: Okay. Um. It's just something I'm writing. It's not finished. Okay.
        Yue: “He had sold papers there for nineteen years. He could tell when a train was late by how many people were suddenly interested in the weather.”""", pose="read")
    add("kioskdetail_4", "Me: I like that.")
    add("kioskdetail_5", "Yue: Really? I was going to cut the weather.", pose="concern")
    add("kioskdetail_6", "Me: Don't cut the weather. What happens next?")
    add("kioskdetail_7", """
        Yue: I don't know! I've got two endings, and I don't know which one it is.
        She put them both face down on the desk, so I couldn't see.
        So this was what the hundred pages were. I'd been worried that it was homework.
        Yue: Okay, you tell me. In Mandarin.""")
    add("who", "Yue: {她还在等谁？|Tā hái zài děng shéi?|Who is she still waiting for?}",
        [["Someone on the train?", "train"], ["The man at the kiosk?", "kiosk"]])
    add("train", """
        Yue: That's the first ending!
        Yue: I thought so too. I thought so for about sixty pages.""", "offer", pose="think")
    add("kiosk", """
        Yue: You think so?
        Yue: He's got a clock. It's in the first chapter. You can only see it from where he sits. I keep waiting for somebody to ask me about the clock.""", pose="tease")
    add("offer", """
        She put the pages back in order. It took her a lot longer than it should have.
        Yue: So. That was Camille, on the phone. She's making a course, for beginners, and she wants me to write some of it.
        Me: That's great!
        Yue: It is. And they'd pay me for it. And in spring there might be a job. Teaching.""", pose="think")
    add("job_1", """
        Me: In Lyon.
        Yue: In Lyon.
        The first thing I thought about was my Saturdays. I'm not proud of that.""")
    add("job_2", """
        Yue: I don't know yet. I asked her if I'd really have to be there.
        Yue: She said, “Would that be so awful?”""", pose="think")
    add("job_3", "Me: How long have you known?")
    add("job_4", """
        Yue: ……
        Yue: A while. Since before I asked you about the copy shop.""", pose="wry")
    add("job_5", """
        That was weeks ago, the day it rained. She'd rung me up about a hundred pages, and I'd asked her if it was single-sided.
        I'd talked to her so many times since then. I'd told her all about the show, and the shop, and the washing powder. I hadn't once asked how she was.
        Me: I'm sorry. I should've asked.
        Yue: How would you know to ask? I said there was somebody at the door.
        Me: I knew there wasn't anybody at the door.
        Yue: …Oh.""")
    add("blue", """
        Yue: When I came home I was going to write in the mornings. That was the whole plan.
        Yue: And then somebody cancelled, and I worked out how much money that was, and I got scared, and I took on three more people.""", pose="concern")
    add("weeks_1", "Yue: So then I thought, fine, I'll write after dinner.")
    add("weeks_2", "Me: That sounds hard.")
    add("weeks_3", """
        Yue: I don't even get to the hard part. I sit down for a minute after the washing-up, and then it's three in the morning.
        Yue: And I'm still in my apron.""", pose="wry")
    add("weeks_4", """
        The printer switched itself on and pushed out an empty page.
        Yue: Not now.""")
    add("weeks_5", """
        Yue: I did like it there, you know.
        Yue: I don't think I've ever told you that. I only ever tell you about the rain.""", pose="think")
    add("class", """
        Me: What did you like?
        Yue: Thursdays. I had eight of them, on Thursday nights. They came straight from work, and they were all exhausted.
        Yue: There was one man who fell asleep. Every week! He didn't even take his coat off.""")
    add("rent", """
        Yue: I took it very personally. Every Wednesday I'd sit there and try to think of something that would keep him awake.
        Yue: And one week I made up a landlord who wouldn't give him his deposit back. And he got so angry! He was still arguing with me about it on the stairs!""", pose="laugh")
    add("back", "Me: Did he get it back?")
    add("half", "Yue: Half of it. I wanted him to come the next week.", pose="tease")
    add("thursday_1", "Me: And he came.")
    add("thursday_2", """
        Yue: He brought a receipt!
        Me: What receipt?
        Yue: For the deposit! He'd made one, at work! It had my name on it, and the dates, and he'd spilled coffee on it so that it would look old!""", pose="welcome")
    add("thursday_3", "Me: He made it at work.")
    add("thursday_4", """
        Yue: He'd even put an address on it! It was my dentist!
        Yue: I had a whole lesson ready about going to the bank, and I couldn't do any of it. We just did the receipt. For an hour. He was so happy.
        Yue: And he was awake.""", pose="laugh")
    add("thursday_5", """
        She was laughing, and then she wasn't, and neither of us said anything for a bit.
        She was still holding my strip of paper. There was ink all over it by now.""")
    add("thursday_6", """
        Yue: I nearly told you. Lots of times.
        Yue: But you always say “see you next week” when you go. And I'd think, okay, I'll tell you next week, then.""", pose="concern")
    add("pause", """
        Yue: I miss Thursdays. And I miss knowing how much money I'll have at the end of the month.
        Yue: But then if I even have to move a lesson, I think, that's it, they'll find somebody else. And I don't want them to.
        I think “they” was me. I wasn't going to find somebody else.""",
        [["What happens to our Saturdays?", "dates"], ["Can I hear the next paragraph?", "page"]], pose="concern")
    add("dates", """
        Yue: You've got your Saturdays. That's definite. All the way to the end of term.
        Yue: And if anything changes after that, I'll tell you first. Before anybody.
        Me: Before Xia?
        Yue: Definitely before Xia. Here, I'll write them down for you.""")
    check("saturday", """
        Yue: {这学期最后一节课是二月十五号。|Zhè xué qī zuì hòu yì jié kè shì èr yuè shí wǔ hào.|Our last lesson this term is on February fifteenth.}""",
          "Circle February 15", "Circle February 5", """
        Yue: No, not the fifth! {十五|Shí wǔ|Fifteen}. You're giving me ten days off!
        Me: Oh! Sorry.""",
          card="Current term|February · 5 / 15|Saturday lessons")
    add("saturday_ok", """
        She put a circle round every one of them, in pen, and I held the paper still for her.
        There were more left than I'd thought. I counted them twice.""")
    add("calendar_1", """
        Me: You can tell me before you've decided, too.
        Me: I probably won't know what to say. But you could tell me.""")
    add("calendar_2", """
        Yue: ……Okay.
        Yue: Okay. I will.
        Yue: I'll print you a clean one. I've got ink all over this.""", "accounts")
    add("page", """
        Yue: The next one? Okay. Hang on.
        It took her a moment to start.
        Yue: “He put out tomorrow's papers. She folded yesterday's under her arm, and went to buy another.”""", pose="read")
    add("newspaper_1", "Me: Is it cheaper if she buys tomorrow's today?")
    add("newspaper_2", "Yue: I don't know! Nobody's ever asked me that.", pose="laugh")
    add("newspaper_3", "Me: Has anybody else read it?")
    add("newspaper_4", """
        Yue: Just Grandma.
        Me: Did she like it?
        Yue: She said the kiosk wouldn't be open that early.""", pose="think")
    add("newspaper_5", "Me: I'd like to keep this bit. If that's okay.")
    add("keep", """
        Yue: The bit I tore off? It's covered in ink.
        Me: I don't mind.
        Yue: …Okay. Yes. Have it.
        Yue: And you've still got your Saturdays, you know. All of this term. I should've said that first.""")
    add("accounts", "Yue: I was going to tell you it was my accounts.", pose="wry")
    add("hundred", "Me: A hundred pages?")
    add("bad", """
        Yue: I know. And I'd already told you how many there were.
        Yue: I'm really not good at this.""", pose="laugh")
    add("knock_1", """
        Then somebody knocked on the door, quite low down.
        ???: Is the horse there?""")
    add("knock_2", "Yue: Oh no, is it that late? Tell him I'm coming!", pose="surprise")
    add("knock_3", "Me: In five minutes.")
    add("knock_4", "Yue: Not you as well.", pose="wry")
    add("end", """
        I let the boy in, and he went straight past me to the cupboard.
        Boy: Nǐ hǎo, mǎ.
        He really did get it right.
        On Sunday Yue sent me a photo of her calendar, with the writing block back on it.
        Me: Good!! Have fun
        Then there was a message from Grandma.
        Grandma: How many people does Xia mean by “a few”?""", alone=True)


def one_more_pair(story, at, run, gift):
    add, check, ning, tong, choices, visited = story.add, story.check, at.ning, at.tong, at.choices, at.visited
    dates = "dates" in choices["w04"]
    story.scene = "family"
    add("start", """
        There was a table coming up the stairs behind me, with two people underneath it, so I squeezed up against the wall to let it past.
        Yue came out onto the landing in an apron.
        Yue: You're here! Hi! Before I forget, this is for you.
        """ + ("It was the new calendar, with all my Saturdays on it." if dates else "It was page ninety-seven. She'd printed me a clean one."))
    add("landing_1", "Cousin: It's stuck. What's it stuck on?")
    add("landing_2", "Me: It's my sleeve.")
    add("landing_3", """
        Cousin: Oh, sorry! Hang on. Don't move.
        I couldn't have moved. I was attached to a table.
        It took three of us to get me off it, and by then I was carrying one end.""")
    add("landing_4", """
        Somebody was handing oranges up through the banisters, and people kept squeezing past us with chairs. I counted four chairs.
        Xia's message had only said “Come at six! We need hands!” So I'd put on my old jumper, and I'd eaten a sandwich before I came out.""")
    if dates:
        add("promise", "Me: Thanks for printing it. What's this on Sunday?")
        add("reply", """
            Yue: That's writing! I did it last week, too. So that's two.
            Me: Two's good!
            Yue: It's very slow. But it's two.""", pose="proud")
    else:
        add("promise", "Me: Oh, you changed the opening hours!")
        add("reply", """
            Yue: I did. And then the train was wrong, so I had to change the train as well.
            Yue: Don't tell Grandma she was right about the kiosk.""", pose="wry")
    add("landing_5", "Grandma: {快进来，把门关上！|Kuài jìn lái, bǎ mén guān shàng!|Get in here, and close the door!}")
    add("landing_6", """
        It was a tiny flat, and it was boiling hot, and something smelled amazing. I started to regret the sandwich.
        There were already five people in there, and Xia had laid the table for four.
        Me: Where do you want this one?
        Me: Xia? You've only laid it for four.""")
    add("few", "Xia: I only counted the people who answered!")
    add("eat", "Grandma: {我数的是吃饭的人。|Wǒ shǔ de shì chī fàn de rén.|I counted the people who are eating.}")
    add("names_1", "Grandma: {拿着。|Ná zhe.|Hold these.}")
    add("names_2", """
        It was a big handful of chopsticks, and none of them matched. I looked for the pairs, and I couldn't even find two the same length.
        One pair had peaches on it. One chopstick was all on its own, and somebody had sharpened it to a point.""")
    add("names_3", "Yue: That one's for the potatoes. That isn't a chopstick any more.", pose="explain")
    add("names_4", """
        Me: So how many pairs do we need?
        I thought I'd better ask, if I was the one handing them out.""")
    add("names_5", """
        Xia: I don't know! I said four! I keep asking them, and they all say they're just leaving, and then they sit down!""")
    add("names_6", "Grandma: {一个一个问。|Yí ge yí ge wèn.|Ask them one at a time.}")
    add("ask", """
        She meant me. I'd thought I was only holding the chopsticks.
        So I went round the room with the chopsticks and asked everybody the same thing.
        Me: {留下来吃饭吗？|Liú xià lái chī fàn ma?|Are you staying for dinner?}""")
    add("one", "Friend: " + ("{给我留个座，我去拍招牌。|Gěi wǒ liú ge zuò, wǒ qù pāi zhāo pai.|Save me a seat, I'm going to photograph the sign.}" if ning
                             else "{我来拍照，也算我一个。|Wǒ lái pāi zhào, yě suàn wǒ yí ge.|I'm taking the picture. But count me too.}"))
    add("two", "Musician: " + ("{我吃一碗就走。|Wǒ chī yì wǎn jiù zǒu.|I'll go after one bowl.}" if tong
                               else "{赶不上车的话，能送我吗？|Gǎn bu shàng chē de huà, néng sòng wǒ ma?|If I miss the bus, can I get a lift?}"))
    add("lift", "Xia: Have you seen the size of the bowls?" if tong else "Xia: I'll drive you. Sit down.")
    add("places_1", "Cousin: {我吃完饭就走。|Wǒ chī wán fàn jiù zǒu.|I'm leaving right after dinner.}")
    add("places_2", "Me: After dinner. So you are staying for dinner.")
    add("places_3", "Cousin: Yes. Unless she wants that table moved again.")
    add("places_4", """
        I gave him the pair with the peaches. He looked at them for a moment, but he didn't say anything.
        Grandma took the potato one back off me on her way past.""")
    check("guest", "Xia: {他吃完饭才走。|Tā chī wán fàn cái zǒu.|He's not leaving until after dinner.}",
          "Keep the cousin’s place", "Put his bowl away", """
        I'd already picked up his bowl. He looked so sad about it.
        Cousin: I said after dinner!
        Oh. {才走|Cái zǒu|Only then leaves}. I gave it back.""", reverse=True)
    add("guest_ok", """
        So that was six. Six bowls and six pairs of chopsticks, if you didn't look at them too closely.
        I went round the table and put them down, and I said everybody's name to myself as I went.
        I didn't have to stop and think about any of the names. In September I'd been writing them on my hand.""")
    check("count", "Grandma: {还差一双筷子。|Hái chà yì shuāng kuài zi.|We're still one pair short.}", "Set seven places", "Six is enough", f"""
        I counted the chopsticks again. Then I counted the people. Grandma, the cousin, Xia, Yue. {at.friend}. {at.musician}.
        Me: No, it's six. That's everybody.
        Grandma pointed at me with the ladle.""",
          card=f"Six pairs out|Grandma · Cousin · Xia · Yue|+ {at.friend} · {at.musician}", reverse=True)
    add("count_ok", """
        Me: Oh. Me.
        Xia: You forgot yourself!
        Me: You said you needed hands. I thought I was carrying things and then going home.
        Xia: Going home where?
        I didn't know what to say to that. I'd really been about to go and look for my coat.
        Grandma already had the seventh pair in her apron.
        Everybody else was sitting down by now, and there were two gaps left.""",
        [["Pull up a stool by the kitchen", "kitchen"], ["Slide in by the window", "bench"]])
    add("kitchen", """
        Yue: Did you really think you weren't eating?
        Me: Nobody said.
        Yue: Nobody ever says! You just sit down! That's the best place, anyway. You get the crispy rice first.""", pose="welcome")
    add("crisp_1", """
        My stool had one short leg, so I kept tipping over to the left. Grandma pushed a bit of folded paper under the leg without stopping, and on her way back she gave me a piece of crispy rice.""")
    add("crisp_2", "Grandma: {趁热吃。|Chèn rè chī.|Eat it while it's hot.}")
    add("crisp_3", """
        Yue: That was always my stool. Ever since I could reach the table.
        Me: Do you want it back?
        Yue: No, no. I'm just telling you about the leg.""", pose="tease")
    add("crisp_4", "Me: Have half of this, then.")
    add("crisp_5", """
        It didn't break in half. One bit was much bigger, and I gave her the big one.
        She gave it back and took the small one.
        Yue: It's fine. I know where there's more.""", "rice")
    add("bench", """
        Friend: Put my coat behind you! That window's freezing!
        Me: Don't you need it?
        Friend: I'm next to the soup!""" if ning else """
        Friend: You can put my coat behind you. The glass gets cold.
        Me: Oh, thank you.
        Friend: Be careful with the left pocket. That's the camera.""", pose="amused")
    add("coat_1", """
        The window had steamed up, and Xia was drawing on it with her finger. It was a big square with six little ones inside.
        Me: Is that the bar?
        Xia: No! It's here! It's this wall!""")
    add("coat_2", "Xia: I bet we'd get six frames on this wall.")
    add("coat_3", "Friend: You have to ask her first." if ning else "Friend: You could… ask her first.", pose="amused")
    add("coat_4", "Xia: I'm going to! After dinner. I always ask first now.")
    add("coat_5", """
        Grandma leaned in between us and wiped the whole window with her apron, wall and frames and everything.
        Xia: Is that a no?""")
    add("coat_6", "Me: I think she just wanted to see out.")
    add("rice", f"""
        Then the rice came round. The {"vinegar" if "sour" in choices["w03"] else "chili oil"} was on the table next to it, and Grandma was watching me.""")
    add("recognize_1", "Me: Oh! This is ours.")
    add("recognize_2", "Grandma: {我是照你写的做的。|Wǒ shì zhào nǐ xiě de zuò de.|I made it the way you wrote it.}")
    add("recognize_3", """
        She got the card out of her apron to prove it.
        It had a big greasy ring on it now, and somebody had written a lot of numbers down the side.""")
    add("recognize_4", "Me: You've changed it, though. You've changed the amounts.")
    add("recognize_5", "Grandma: {没有。我们打了三局。|Méi yǒu. Wǒ men dǎ le sān jú.|No. We played three rounds.}")
    add("recognize_6", "Yue: Just let them eat it.")
    add("recognize_7", """
        I tried it.
        I knew it straight away. It was my first night here. I'd sat on my bed in my coat and eaten out of that bowl, and I hadn't known one single person.
        I kept chewing for longer than I needed to.
        Then I looked up, and there were six people waiting for me to say something about the rice.
        I couldn't really talk yet, so I nodded.""")
    add("taste", "Grandma: {够难吃了吗？|Gòu nán chī le ma?|Is it bad enough?}",
        [["Slide the bottle closer", "more"], ["Move it out of reach", "less"]])
    add("more", "Grandma: {就一滴。|Jiù yì dī.|Just one drop.}", "meal")
    add("less", "Grandma: {好，你说了算。|Hǎo, nǐ shuō le suàn.|Fine. You're the boss.}")
    add("meal", """
        I had two bowls. I didn't tell anybody about the sandwich.
        """ + ("Then Grandma brought the tea out in the celadon cups. She said everything else was dirty." if run["gifted"]
               else "The cousin was trying to find something to lean his phone on."))
    add("group_1", "Cousin: This is good. Who made it?")
    add("credit", "Grandma didn't say anything. She looked at me.",
        [["We made it together.", "together"], ["She did. I wrote it down.", "writer"]])
    add("together", "Me: {我们一起做的。|Wǒ men yì qǐ zuò de.|We made it together.}", "credit_end")
    add("writer", "Me: {她做的，我记的。|Tā zuò de, wǒ jì de.|She made it. I wrote it down.}")
    add("credit_end", """
        Grandma: {那你们也一起洗碗吧。|Nà nǐ men yě yì qǐ xǐ wǎn ba.|Then you can all do the washing-up together too.}""")
    add("group_2", """
        Xia: Photo! Before anybody leaves!
        Cousin: I'm not leaving.""")
    add("tin", """
        We tried to lean the phone on the rice tin, and it slid off, and Yue only just caught it.
        Yue: Wait, wait. I know.
        She took her apron off and folded it up behind the phone, and that held it.""")
    gift()
    add("timer", ("""
        Friend: Wait! I want the sign in it!
        It was only the menu off the kitchen wall. She'd been looking at it since she came in.""" if ning else """
        Haoran was going to take it, so I told him it had a timer.
        Friend: Oh. Then I don't know where to stand.
        Me: Here. Next to me.""") + (f"\n        {at.musician} was drawing the table." if tong
                          else f"\n        {at.musician} ducked so that Grandma could be seen."))
    add("shutter_1", """
        Xia: Okay! Everybody! Three, two…
        There was a knock, and the cousin got up to answer it, right across the front of the camera.
        Xia: No!""")
    add("shutter_2", "Auntie Fang: {吃完了吗？|Chī wán le ma?|Have you finished eating?}")
    add("shutter_3", "Grandma: {碗还没开始洗呢。|Wǎn hái méi kāi shǐ xǐ ne.|We haven't even started the dishes.}")
    add("shutter_4", "Auntie Fang: Oh, good. I've brought dessert.")
    add("shutter_5", """
        So we did it again, with Auntie Fang in it as well.
        Xia: Everybody look at the camera!
        Nobody did. We were all looking at the dessert.""")
    add("end", """
        Grandma liked the second one best.
        All you can see of me in it is one sleeve and my chopsticks. I asked her to send it to me anyway.
        Then there was a huge bang outside, and all the windows shook.""", cue="tap")


def fireworks(story, at):
    add, check, ning, tong, shop = story.add, story.check, at.ning, at.tong, at.shop
    choices, visited = at.choices, at.visited
    story.scene = "family"
    add("start", """
        I saw it before anybody else did, from my end of the bench. The whole window went red.
        Xia: They've started!""" if "bench" in choices["w05"] else """
        I was getting the dry towels down for Grandma, and the whole kitchen window went red.
        Xia: They've started!""")
    add("towels_1", """
        Everybody was going out onto the landing. There were two little kids out there already.
        Girl: You have to look over the roof!
        Boy: No you don't! They're behind the tree!""")
    add("towels_2", "Xia: Coats! Get your coats! Whose is the big grey one? It's got a camera in it!")
    add("towels_3", "Friend: {我的！等等我！|Wǒ de! Děng deng wǒ!|Mine! Wait for me!}")
    add("towels_4", """
        I had one arm in my coat when I noticed Grandma. She was still at the sink, with her hands in the water and one of her sleeves coming down.""")
    add("towels_5", """
        I went over and rolled it up again for her.
        Me: Aren't you coming? We can do these after.""")
    add("towels_6", "Grandma: {饭会粘在碗上。|Fàn huì zhān zài wǎn shang.|The rice will stick to the bowls.}")
    add("go", "Grandma: {你们去吧，回来告诉我是什么颜色。|Nǐ men qù ba, huí lái gào su wǒ shì shén me yán sè.|You go. Come back and tell me what colour they were.}")
    add("rack_1", """
        I got as far as the door.
        I thought about coming back up afterwards and telling her. “Red. And some green.” And she'd say “hm”, and dry the last bowl.
        I took my arm out of the coat again.
        Me: What if we all do it? It'd only take a minute.""")
    add("rack_2", "Grandma: {七个人挤在这儿？|Qī ge rén jǐ zài zhèr?|Seven people, squeezed in HERE?}")
    add("rack_3", """
        Me: In a line!
        Grandma: Hm.""")
    add("rack_4", "Xia came back to see where I was, so I gave her a wet bowl.")
    add("rack_5", """
        Xia: What's this for?
        Xia: Oh. Oh, okay! I need a towel, then. Everybody! Come back in!""")
    add("rack_6", """
        It did work. Grandma washed them and passed them along, and by the time they got to me at the end they were dry.
        I started stacking them up to save space, and the rack tipped.""")
    check("sink", """
        Grandma: {先把碗放这儿，别摞起来。|Xiān bǎ wǎn fàng zhèr, bié luò qǐ lái.|Put the bowls here first. Don't stack them.}""",
          "Spread them out", "Stack them up", """
        I put one more on top, and the whole thing started to go over.
        Grandma: {别|Bié|Don't}!
        She caught it with her elbow.
        Me: Sorry! Sorry.""", reverse=True)
    add("sink_ok", """
        There were seven of us in there. Nobody could move unless somebody else moved first, but everybody had something to do.
        """ + ("Ning was labelling the leftovers." if ning else "Haoran was putting the leftovers in boxes.") + """
        """ + ("Yutong had drawn a fish on the lid of the fish." if tong else "Yu had found a whole fish in there and wanted to know whose it was.") + """
        Xia had found an old menu, and she folded it up to go under the wobbly end of the rack.""")
    add("dishes_1", """
        I lifted the rack up for her, and I saw that there was a drawing on the menu.
        It was a bowl with a little man in it, rowing.""")
    add("dishes_2", "Me: Wait, this is yours.")
    add("dishes_3", "Yue: Don't turn it over! That's for you! I haven't finished it!", pose="laugh")
    add("dishes_4", """
        I'd already turned it over. It was a whole comic.
        In the next picture he'd lost his oar, and he was leaning out over the side with his chopsticks, trying to get it back.
        """ + ("""Me: Is this the noodles? From when you drew me the noodles?
        Yue: You said it was a boat! So now it's a boat!""" if at.lake else """Me: Is this the man from the receipt?
        Yue: I felt bad for him. He was all on his own."""))
    add("comic", """
        There was one empty square left at the end.
        Yue: I don't know how to finish it. I've been trying since October. Do you want to do it?
        She gave me the pen. The bottom of the page was getting wet already, so I couldn't think about it for very long.""", [["Draw a rescue boat", "rescue"], ["Give the rower a spoon", "spoon"]])
    add("rescue", """
        I drew the red boat from the packet, with one sail and three waves, coming to get him.
        Yue looked at it for a while.
        Yue: Oh, that's good. He's been out there for ages.""", "comic_end")
    add("spoon", """
        I drew him a spoon. It came out nearly as big as the boat.
        Yue: He can't lift that!
        Me: Somebody'll have to help him, then.
        She took the pen back and drew a second man at the other end of it.""")
    add("comic_end", "Yue: Hold it up, I want a picture of it before it gets any wetter.", pose="welcome")
    add("dishes_5", """
        She couldn't get it all in, so she took a step back, and then another one.
        Me: Yue, the shelf…""")
    add("thud", "I caught one of the oranges.", cue="tap", alone=True)
    add("shout", "Grandma: {月！你又碰倒什么了？|Yuè! Nǐ yòu pèng dǎo shén me le?|YUE!! What did you knock over this time??}")
    add("bowl", "Yue: {是果盘，没事！|Shì guǒ pán, méi shì!|Just the fruit bowl! It's fine!}", pose="surprise")
    add("long", "Grandma: {还要多久？|Hái yào duō jiǔ?|How much longer?}")
    add("five", """
        Yue: {五分钟。|Wǔ fēn zhōng.|Five minutes.}
        It took me a second to notice that I'd understood all of that.
        I hadn't translated it. I hadn't even tried to. Two people were shouting at each other in a kitchen, and I knew what it was about.
        Now they were both looking at me.""", [["Take Grandma’s side", "side"], ["Cover for Yue", "cover"]], pose="wry")
    add("side", "Me: {你上次也是这么说的。|Nǐ shàng cì yě shì zhè me shuō de.|That's what you said last time.}")
    add("forty", """
        Grandma: {上次等了四十分钟！|Shàng cì děng le sì shí fēn zhōng!|Last time I waited FORTY minutes!}
        Yue: You're supposed to be on my side!
        Me: I know! Sorry!""")
    add("friends_1", """
        Grandma was still telling people about the forty minutes when we got downstairs.
        Auntie Fang: Was that the time with the bamboo shoots?
        Grandma: That was the time with the bamboo shoots.""")
    add("friends_2", "Yue: Everybody knows about that. Everybody.", pose="concern")
    add("friends_3", """
        Me: It's just the people here, I think.
        Yue: And the ones who saw the video.
        Me: …And them.""")
    add("friends_4", "Yue: Don't tell me how many.", "sky", pose="wry")
    add("cover", """
        Me: {我来收拾，你们先去吧。|Wǒ lái shōu shi, nǐ men xiān qù ba.|I'll clear up. You two go ahead.}""")
    add("lid", """
        Yue stayed behind and helped me with the last few lids.
        We were halfway down the stairs when we noticed that she was still carrying the fruit bowl.""")
    add("orange_1", """
        Me: We should take that back up.
        Yue: If I go back up she'll find me something else to wash.
        So we sat down on the stairs and shared an orange. We could hear the fireworks, but we couldn't see any.""")
    add("orange_2", "Yue: Were you covering for me, up there?", pose="think")
    add("orange_3", "Me: A bit.")
    add("orange_4", """
        Yue: Thank you.
        Yue: I'd have been fine, though. It was only the fruit bowl.
        Me: I know.""", pose="proud")
    story.scene = "courtyard"
    add("sky", """
        When we got out there it had stopped. There was just a lot of smoke, and a car alarm going off somewhere behind the building.
        Me: I think we missed it.
        I felt terrible. Doing the dishes had been my idea. I'd wanted Grandma to see it, and now nobody had.""")
    add("wait_1", """
        Neighbor: Is that it?
        Xia: I don't know. There might be more.
        We all looked at the smoke. Nobody wanted to be the first to go in.""")
    add("wait_2", "Grandma: {冷，把手放进口袋里。|Lěng, bǎ shǒu fàng jìn kǒu dai lǐ.|It's cold. Put your hands in your pockets.}")
    add("wait_3", """
        I hadn't heard her come down. She had somebody else's coat on, and there was still a towel over her shoulder.
        Me: I'm sorry. You came all the way down, and there's nothing.
        She looked at the smoke, and then she looked at my hands, so I put them in my pockets.
        There was a sweet in one of them. It had been in there for weeks.
        Me: Um. Do you want this?""")
    add("wait_4", "Grandma: {一人一半。|Yì rén yí bàn.|Half each.}")
    add("wait_5", "Me: Half? Of this?")
    add("wait_6", """
        She put it down on the wall and hit it with her door key. It broke, more or less, and she gave me the bigger bit.
        Me: No, you have…
        Grandma: Eat.""")
    add("wait_7", """
        Xia: I'm freezing. Somebody talk to me.
        Xia: Show me that picture you wouldn't let me hang up. The one from the first day.
        We all stood round the phone, because it was a bit warmer like that. I kept one eye on the sky.""")
    add("gate", """
        Friend: Here. Look at him! That's the owner of the print shop. He was so happy that somebody needed directions!""" if shop else """
        Friend: Here. That's the bell in the passage. See how low it is? You hit your head on it too, Xia.
        Xia: I did not!""", pose="amused") if ning else add("gate", """
            Friend: This one. That's the owner of the print shop. He held that arrow up the whole time.
            Friend: He asked me about it last week, so I gave him a copy.""" if shop else """
            Friend: This one. That's the bell in the passage.
            Friend: You hit your head on it as well. I wasn't going to say anything.
            Xia: You just did!""", pose="amused")
    add("old", "Friend: That was this year! It feels like ages ago!" if ning else """
        Friend: I put that one in my application. They wanted to know what you'd show somebody on their first day.""")
    if ning:
        add("months", """
            She kept scrolling back. It was the same few streets again and again, and everybody's coats got thinner and thinner.""")
        add("signs_1", "Me: You must have done a lot more than twelve hours.")
        add("signs_2", "Friend: Loads more! I only put twelve because there wasn't any more room on the form.")
        add("signs_3", """
            Then it was sunny, and there were three bakeries in a row, all with red signs.
            Me: That's where I got lost!
            Friend: It is! I went back and took a picture of it.""")
        add("signs_4", """
            Friend: I still look for you when I go past there.
            Me: I know the way now.
            Friend: I know you do! I still look!""", pose="amused")
    else:
        add("thumb", "Me: With the thumb?")
        add("uni", """
            Friend: With the thumb.
            Me: Good.""", pose="amused")
        add("application_1", "Me: Have you heard anything yet?")
        add("application_2", """
            Friend: They wrote to ask me if they'd spelled my name right.
            Friend: I read it about six times. I thought it might mean something.""")
        add("application_3", "Me: And had they?")
        add("application_4", "Friend: Yes. I asked my mother to check as well.", pose="amused")
        add("application_5", """
            He was about to put his phone away, but then he stopped and sent the picture to all of us.
            Me: Oh, you're in this one!
            Friend: You can only see my thumb.
            Me: It's a good thumb.""")
    add("ask", """
        Still nothing. Grandma had started looking at the door.
        I had that recording from the show, and I hadn't played it to anybody yet. I thought it might keep everybody outside for another minute.
        Me: {可以放给大家听吗？|Kě yǐ fàng gěi dà jiā tīng ma?|Can I play it for everybody?}""",
        card="Private recording|Corrected program|" + ("Pencilled repeat" if "repeat" in choices["w02"] else "New title pasted over the old one"))
    add("yes", "Musician: " + ("{只放入座那段。|Zhǐ fàng rù zuò nà duàn.|Only the part where they sit down.}" if tong
                               else "{只放开场白。|Zhǐ fàng kāi chǎng bái.|Only the introduction.}"))
    add("seat", """
        We all put our heads together over my phone.
        There were chairs, and people taking their coats off, and somebody coughing. And then, right next to the microphone:
        Xia: Whose bag is this? Can I please have my seat back?""")
    add("bag_1", "Xia: I never did find out whose that was.")
    add("confess", """
        Yue looked at my bag, and then she looked at me.
        I'd been hoping that this would never come up.""", [["Own up", "mine"], ["Let Yue tell it", "hers"]])
    add("mine", "Me: {是我的。|Shì wǒ de.|It was mine.}", "bag_end")
    add("hers", "Yue: Ask whoever drew you the star.", pose="tease")
    add("bag_end", """
        Xia: It was you?
        Xia: I asked everybody in that room! I asked you!
        Me: I know. I'm sorry.
        Xia: What was in it? It weighed a ton!""")
    add("bag_2", """
        Me: Books, mostly.
        Me: And… I think I've still got one of your tapes.""")
    add("bag_3", "Xia: ……Which one?")
    add("bag_4", """
        Then a little boy on the steps started counting down from ten. I don't think he knew anything. He just wanted to count.
        Somebody up on a balcony joined in, and then we all did. I counted louder than anybody. I really wanted him to be right.
        We'd only got to four when it went up.""")
    story.scene = "fireworks"
    add("flash", """
        I'd got my phone out to take a picture of it. But I wanted to see if Grandma was watching, so I looked round, and I took one of her instead.""", cue="reveal")
    add("colour_1", "Grandma: {绿色的！看见了吗？|Lǜ sè de! Kàn jiàn le ma?|Green! Did you see it?}")
    add("colour_2", "Me: {我以为是金色的。|Wǒ yǐ wéi shì jīn sè de.|I thought it was gold.}")
    add("colour_3", "Grandma: {看窗户。|Kàn chuāng hu.|Look at the windows.}")
    add("colour_4", """
        She took me by the shoulders and turned me round.
        It was in all the kitchen windows, all the way up the building.
        Me: Oh. It is green.""")
    add("colour_5", "Yue: Do you want me to take one of the two of you?", pose="welcome")
    add("colour_6", "Me: No, it's okay. I've got one.")
    add("colour_7", """
        You can't see any fireworks in it. There's a bit of Xia's scarf in the corner, and it isn't quite in focus.
        But Grandma's laughing, and she's got half a sweet in her cheek.""")
    add("colour_8", """
        I sent it to her, and I heard her phone go off in her pocket.
        Grandma: Who's writing to me now?""")
    story.scene = "family"
    add("stool", """
        When we got back upstairs they were already dealing the cards.
        Grandma: {把厨房的小凳子拿来。|Bǎ chú fáng de xiǎo dèng zi ná lái.|Get the little stool from the kitchen.}""")
    add("now", """
        I thought it was for somebody else.
        Me: {现在吗？|Xiàn zài ma?|Now?}""")
    add("stand", "Grandma: {难道你想站着打牌？|Nán dào nǐ xiǎng zhàn zhe dǎ pái?|Do you want to play standing up?}")
    add("cards_1", """
        Auntie Fang had dealt five hands again. There were only four people playing.
        I'd seen her do that at the stall. I'd thought she'd made a mistake.""")
    add("cards_2", "Auntie Fang: {你会打了吗？|Nǐ huì dǎ le ma?|Can you play yet?}")
    add("cards_3", "Me: {会一点。|Huì yì diǎn.|A little.}")
    add("cards_4", "Grandma: {那就坐这儿。|Nà jiù zuò zhèr.|Then sit here.}")
    add("cards_5", """
        There wasn't a free place, though. The fourth player was still sitting there.
        She finished her tea, and got up, and dried her cup with the towel. It was the chipped one.
        Then she put it down in front of me, upside down.
        Fourth player: There you are, dear.""")
    add("chipped", "Me: You brought it with you? From the stall?")
    add("cup_owner", "Fourth player: {当然了。不然谁知道我坐哪儿？|Dāng rán le. Bù rán shéi zhī dào wǒ zuò nǎr?|Of course. How else would anyone know where I sit?}")
    add("hand", """
        She stood behind me for the first few rounds and pointed at the card I should play.
        After a while she stopped pointing. I looked round, and she'd gone off to talk to her husband.""")
    add("trick", """
        In the end there was only one trick left, and it was between me and Auntie Fang.
        I looked at Grandma. She looked straight back at me and didn't say anything.
        I had one good card.""", [["Spend the high card", "high"], ["Keep it for the next hand", "low"]])
    add("high", """
        I played it, and I won.
        Auntie Fang: She taught you that!
        Grandma: I didn't say a word.
        She gave me the chalk so that I could write it down myself.""", "tally")
    add("low", """
        I saved it for the next hand.
        Me: What? What did I do?
        Yue: That was the last hand.
        Me: Oh.
        Grandma laughed so much that she had to take her glasses off.""")
    add("tally", "Auntie Fang: {再来一局吗？|Zài lái yì jú ma?|Another round?}")
    add("playhand_1", "Me: {发牌吧。|Fā pái ba.|Deal.}")
    add("playhand_2", "Then everybody's phone buzzed at the same time.")
    add("spring", "Friend: {春天哪天早上去骑车？谁有打气筒？|Chūn tiān nǎ tiān zǎo shang qù qí chē? Shéi yǒu dǎ qì tǒng?|Which morning shall we go cycling in spring? Who's got a pump?}",
        card="Group chat|Spring ride|Unread · 1")
    add("end", """
        I didn't have a bicycle. I'd have to ask somebody about that.
        Me: I'm in
        I put my phone away and turned the chipped cup the right way up.
        Somebody filled it for me, and Auntie Fang started to deal.""")
