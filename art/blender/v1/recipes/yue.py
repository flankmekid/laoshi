"""Low corner study based on the in-app landscape composition."""
def study():
    walnut, trim, steel = "walnut", "endgrain", "ink"
    section("shell")
    box(0,0,-.12,4.52,3.54,.19,trim)
    for i in range(16):
        box(0,-1.64+i*.217,-.024,4.39,.216,.048,
            "plank",.005)
    for z,h in [(1.45,2.9),(.065,.13),(2.86,.08)]:
        col = trim if z < 1 else "plaster"
        box(0,1.73,z,4.5,.16 if z!=1.45 else .12,h,col)
        box(-2.2,-.03,z,.16 if z!=1.45 else .12,3.4,h,col)
    box(-2.1,0,1.82,.12,3,1.75,steel)
    study_window(True)
    for y in [-1.46,1.46]:
        box(-1.946,y,1.82,.056,.055,1.74,steel)
    for z in [.98,2.32,2.66]:
        box(-1.945,0,z,.06,2.97,.055,steel)
    box(-2.01,0,.92,.35,3.08,.075,"stone")
    section("desk",(-1.61,-.3,0),"learn")
    box(-1.61,-.3,.76,.83,2.44,.08,walnut)
    for x in [-1.92,-1.31]:
        box(x,-.3,.646,.06,2.29,.155,trim)
        for y in [-1.4,.8]:
            box(x,y,.36,.098,.098,.72,walnut)
    section("seat",(-.965,-.37,0))
    for x in [-1.16,-.77]:
        for y in [-.59,-.15]:
            tall = .95 if x> -1 else .45
            box(x,y,tall/2,.055,.055,tall,walnut)
    for z in [.68,.86]:
        box(-.77,-.37,z,.058,.48,.122,walnut)
    box(-.965,-.37,.43,.48,.54,.07,walnut)
    box(-.965,-.37,.485,.44,.49,.068,"414654",.032)
    section("journal",(-1.59,-.18,.8),"reading")
    for sign in [-1,1]:
        for i,col in enumerate([trim,ivory]):
            shape("box",(-1.59,-.18+.115*sign,.817+.016*i),
                  (.305-i*.01,.23, .015),col,.005,(-sign*.09,0,0))
    section("mug",(-1.69,-.74,.8),"keepsake")
    disk(-1.69,-.74,.89,.158,.18,"indigo")
    disk(-1.69,-.74,.981,.13,.003,trim)
    ring(-1.69,-.663,.901,.047,.011,"indigo", (math.pi/2,0,math.pi/2))
    section("books",(1.13,1.39,0),"library")
    box(1.13,1.57,.54,1.71,.045,1.08,trim)
    for x in [.29,1.97]:
        box(x,1.39,.54,.065,.41,1.08,trim)
    for z in [.08,.575,1.07]:
        box(1.13,1.39,z,1.77,.44,.07,walnut)
    colors = ["47596c","697455","ceb69b","8a5043","d4caba","485454","a77a57"]
    for row in range(2):
        for i in range(19):
            h = .32+.018*((i*7+row)%6)
            box(.374+i*.084,1.37,.115+.495*row+h/2,.081,.303,h,
                colors[(i*i+3*i+row+i//3)%7])


if args.view == "D":
    builders["yue"] = study
