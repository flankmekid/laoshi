// Run from the repository root with the local v2.4 art sources installed.
import { readFileSync, mkdirSync, writeFileSync, existsSync } from 'node:fs';
import { join, extname } from 'node:path';

const root='art-inbox/v2.5/Gemini-Through-Winter';
const original='art-inbox/v2.4';
const story=JSON.parse(readFileSync('web/src/lib/story-art.json','utf8')).story;
const refs={
  campus:original+'/masters/wide-v-mobile.png',
  detail:original+'/masters/close-v-mobile.png',
  study:original+'/Gemini-Arrival/airport/03-interior.jpg',
  studio:'web/static'+story['a01.arrival.v'].image.desktop,
  night:'web/static'+story['yue.night.landscape'].image.desktop,
  street:original+'/Gemini-Arrival/printshop.jpeg',
  alley:original+'/Gemini-Arrival/passage.jpeg',
  ning:original+'/masters/xu_ning-neutral.png',
  haoran:original+'/masters/lin_haoran-neutral.png',
  yue:'web/static/yue/v1/welcome.png',
  winter:'web/static/yue/v1/winter/listen.webp',
  festival:'web/static/yue/v1/festival/welcome.webp',
};
const entries=[];
function kit(group,id,images,text){
  const dir=join(root,group,id);
  mkdirSync(dir,{recursive:true});
  const names=images.map((key,i)=>{
    const env='env.'+key+'.v';
    const src=refs[key]??'art/production/experimental/proofs/masters/'+env+'/'+env+'/preview.png';
    const name='0'+(i+1)+'-'+key+extname(src);
    const target=join(dir,name);
    if(!existsSync(target))writeFileSync(target,readFileSync(src),{flag:'wx'});
    return name;
  });
  const prompt=text.replace('{images}',names.join(', '));
  writeFileSync(join(dir,'PROMPT.txt'),prompt.trim()+'\n');
  entries.push(group+'/'+id);
}
const backgrounds=[
 ['a02-residence-office','campus detail study','A modest residence office at a Hangzhou university. From the student side of a chest-high scuffed wooden counter, see an open lending cupboard, a squat step stool and a wooden date board with blank movable tiles. A white phone adapter sits on a shelf beside a plain enamel mug. Empty space on the right where bags can be parked. Pale early light, old blue floor tiles.'],
 ['a02-first-night','studio night','Use the first image as the exact room plan. Same tiny student studio at blue hour, camera at seated eye level. A neatly folded sheet at the foot of the narrow bed, a warm desk lamp, an open cable plugged into a white adapter and tidy empty floor near the bed and window. The suitcase is still missing. Leave cardboard box placement to a later insert.'],
 ['a03-doorway','study detail','Looking in from a narrow sunlit landing outside Yue’s apartment. An open pale wood door, a taped buzzer with a blank strip of masking tape, several empty dark wood photo frames leaning inside by size. A brass screw on the sill. A glimpse of the actual study in reference one. Leave room for Xia to stand just right of center.'],
 ['a03-shared-desk','study night','Daytime reverse angle from two chairs side by side at Yue’s familiar desk. Looking over a notebook, stack of four books with little dents from a webcam stand, small ivory porcelain cup with a fine gilt lip safely on a saucer. Near the door a hook for keys and a sliver of cleaning cupboard. Preserve the existing window, wood tones and architecture.'],
 ['a03-west-lake','lakeside.wide lakeside.bench campus','West Lake, Hangzhou. Autumn morning around eleven, pale green water, far hills softened by mist, arching willows. A lakeside path with wooden bench, the edge of a little groundskeeper cart. A single snowy egret just behind the near bank, tiny yellow foot lifted. Leave the far bank visible for an unseen saxophonist.'],
 ['a03-noodle-shop','teahouse.counter study street','A crowded-looking but empty neighborhood noodle shop in Hangzhou, daylight and mild steam. A worn stainless serving hatch with nested white bowls, two tiny saucers of peanuts, a pot of chopped spring onions. Through the courtyard door see the adjoining teahouse with dark timber lattice and a stone arch. A real inexpensive lunch spot.'],
 ['a04-teahouse','teahouse.wide teahouse.table study','The teahouse next to a small noodle shop. Early afternoon. A low window recess being measured, a rolled poster touching a closed black guitar case, spirit level on the floor, slim display rail against the wall, a silver refrigerator visible through a service opening. Dark timber lattice around a stone arch to the courtyard.'],
 ['a04-arch','teahouse.counter alley detail','Small shared back courtyard, eye level. A shallow stone arch with a single lighter replacement brick, dark timber lattice on the left, noodle hatch on the right. A waist-high wall just wide enough to rest two sealed noodle bowls. Chalk mark on paving, one parked delivery scooter and a distant idle drill. Warm noon bounced light.'],
 ['a05-tea-stall','teahouse.table street study','Grandma’s open-front neighborhood tea stall on a quiet lane. Move the table outside under a faded green awning. Low wooden stools, kettle with a short spout, wipeable blank chalkboard, sheltered plant ledge with small cuttings. Set one upside-down off-white cup on the edge of a round card table. An everyday local gathering spot.'],
 ['a06-lake-rain','lakeside.wide lakeside.pavilion campus','Same West Lake path in heavy late-autumn rain. Water dark jade, old timber bench, willows, a small cart shelter with corrugated eaves. Across the wet road a shop sign being repainted, all characters indistinct, a bus shelter and a bicycle reflected in wet paving. No egret. A corner of a navy umbrella high at the edge.'],
 ['a06-copy-shop','street alley','View from the wet entrance into a tiny copy shop near the lake. Fluorescent spill on a cutting mat, a milky roll of clear polypropylene, large printer, mug on a deep sill. In the center a sample print with a tiny blue ink bleed in the white margin. A bus stop through the glass. Different shop from the campus print shop.'],
 ['a06-rain-bus','street alley','View across the rear seats of an almost empty Hangzhou city bus at dusk. Raindrops in focus on one broad pane, blurred storefronts, stop bell and yellow grab rail, a navy umbrella dripping at the edge. A dry paper folder and a tiny ticket in the foreground.'],
 ['a06-bar-scout','bar.wide bar.counter night','Small neighborhood jazz bar before the show. Overcast afternoon. Empty walls for a student exhibition, six two-seat tables, a deep windowsill, a low timber stage and a single microphone stand. A backlit test print taped inside the glass. Cool rainy street outside.'],
 ['w01-setup','bar.wide bar.stage study','The same small jazz bar on a cold dry morning before opening. Six tables, deep front windowsill and low stage. Eighteen small simple frames stacked face down, menu holders in a carton, oversized dark work coat on a hook, coiled floor-polisher lead. Keep the walls bare. Winter sunlight reveals dust.'],
 ['w02-show-rack','bar.stage bar.wide night','Warm amber show night in a small jazz bar. Six framed photographs of neighborhood details on a wall, other prints in a freestanding browsing rack. Single microphone with a cable marked with yellow tape, a wooden stool, acoustic guitar resting safely on a stand. A listening seat beside the window. No menu displays.'],
 ['w02-show-tables','bar.stage bar.wide night','Warm amber show night in a small jazz bar. Student photos displayed upright in clear acrylic menu holders on six small tables, three images per table, softly suggested in perspective. A low stage, one microphone with yellow tape, a wooden stool and guitar on a stand. Keep the walls bare. No browsing rack.'],
 ['w02-window-seat','bar.counter bar.wide night','Interior of the same bar after closing. An empty bentwood chair beside a broad rain-streaked window, one folded program, coiled cable and a pair of headphones. The last bus glides by outside as a streak of soft warm light. A few torn ends of yellow tape. Quiet, level seated point of view.'],
 ['w03-last-shop','street night','A Hangzhou corner grocery moments before it closes. View along a short aisle, washing powder on one side and rows of colorful packet noodles on the other. Half-lowered metal shutter and blue freezer light, a packet with a simple red sailboat emblem near the center. All packaging marks painterly and illegible.'],
 ['w04-page-97','study night','Yue’s actual study, cold clear Saturday morning. Shared desk at a three-quarter angle. Small home printer halfway through feeding a creased manuscript page, stack of roughly a hundred sheets, a calendar with a blue rectangle, tiny ink stain. Keep the calendar and manuscript marks illegible. Leave room for the speaker sprite.'],
 ['w05-grandma-dinner','grandma.wide grandma.table night','Grandma’s lived-in Hangzhou home during a winter family dinner. Warm overhead lamp, round table extended with a folding table, bench by a cold window, small stool beside the kitchen doorway. Seven rice bowls and pairs of chopsticks, a few shared platters and a rice tin. A bowl full of mandarins on a separate sideboard.'],
 ['w06-kitchen','grandma.table grandma.wide night','The narrow kitchen next to that dining room after dinner. Off-white tiled sink, seven white bowls spread out on towels, a slightly crooked metal dish rack propped up with a folded menu, lidded leftovers and strips of masking tape. Fruit bowl visible through the doorway.'],
 ['w06-courtyard','grandma.moon_gate night','Winter night outside Grandma’s home. Upward eye line from a residential courtyard through a moon gate. Weathered apartment facades, open balconies, amber kitchen windows and a bare tree silhouetted against an empty indigo sky. Leave the sky empty for the pause before the fireworks.'],
 ['w06-fireworks','grandma.moon_gate night','Same moon-gate courtyard looking up at residential balconies on a winter night. One delicate spreading gold firework above the roofline near center, the last traces of green reflected in the upstairs kitchen glass. Faces will be separate. Preserve dark blue negative space and a luminous painterly haze.'],
 ['w06-last-hand','grandma.table night','Late evening in Grandma’s dining room. After the meal the small folding table is now a card table with worn playing cards, a chalk stub, a plain little off-white cup turned upright, hot tea being poured in a slender stream from a kettle spout just outside the frame. A phone lies face down nearby. Warm intimate close view.']
];
for(const [id,refs,brief] of backgrounds){
  kit('01-backgrounds',id,refs.split(' '),`Generate ONE finished 16:9 landscape visual novel background for Laoshi, ideally 3840 × 2160, minimum 1920 × 1080.

${brief}

Attached references — {images}. The painted references set the line weight, restrained color, perspective and soft atmospheric light. Any rough 3D preview is only a spatial guide. Redraw it completely, with the lived-in materials and fine edges of the painted references. Hangzhou today, ordinary and specific.

Keep the main detail in the central 30% of the width, 20–53% down the frame for a tall phone crop. Keep the bottom third quiet for dialogue. Full bleed. No people, hands, silhouettes, legible text, captions, logos, UI, borders, panels or watermark. Return one painting only.`);
}

const props=[
 ['a02-bedside','studio night','First-night phone photo. An upturned cardboard carton by a narrow bed, shipping label facing camera, white disposable toothbrush packet propped up behind a bowl of rice, glowing desk lamp and a little folded seasoning wrapper with a red boat, one sail and three waves. Label unreadable.'],
 ['a02-window','studio night','First-night phone photo. An upturned cardboard carton against the studio window, takeaway rice and a little folded packet with one red sailboat and three waves. Mirror the packet in the glass. Two badminton rackets caught in a courtyard tree in the distance.'],
 ['a03-prints','study detail','Two photographic prints on Yue’s desk. A wide sunlit street photograph underneath and a second tight crop of the very same shopfront showing a crooked price tag. No lettering. A single tiny brass screw beside them.'],
 ['a04-lids','teahouse.table study','Overhead of a low brick wall. Two sealed white takeaway noodle bowls, one plain lid and one lid with a tiny hand-drawn spring onion in black ink, folded receipt, torn paper handles.'],
 ['a05-chipped-cup','teahouse.table study','Close, low view of one inverted, simple cream porcelain cup on a worn stall table. Smooth undamaged drinking rim touching the wood. A tiny crescent missing from the raised foot at the top. Steam from an adjacent pot, chalk and cards softly out of focus.'],
 ['a05-celadon','grandma.table study','Open newspaper parcel around six small matching celadon cups nestled around a celadon teapot. A modest family set, soft jade glaze, no gold. A small blank paper slip on top, newspaper texture with faint score marks. No chipped cup.'],
 ['a06-ticket-ning','street ning','A wet bus window behind a small paper ticket on a dry folder. Blue pen sketches of two slanted old brush-painted shop sign shapes on the back of the ticket, unfinished strokes wandering as the bus turns. The person reference is palette only.'],
 ['a06-ticket-haoran','street haoran','A dry plastic sleeve and small bus ticket resting by a wet window. Leave room on the back of the ticket for an application number to be added later. Dark pen, a small drop of rain caught on the sleeve. The person reference is palette only.'],
 ['w01-seating-plan','bar.wide study','Top-down on the counter. Simple pencil plan of six tables, an irregular translucent half-moon grease stain from breakfast, a star and one arrow in pencil pointing to the stain. A white paper bag of steamed buns in one corner.'],
 ['w02-repeat','bar.counter night','A single warm cream folded program on a bar counter. A pencilled musical repeat sign with dots and two bars, soft eraser debris, a short pencil and a strip of yellow tape. No readable words.'],
 ['w02-headphones','bar.counter night','Cream folded program with a fresh strip of slightly lighter paper glued over its old title. Closed-back wired headphones and a neatly coiled black lead beside it. The strip is blank for typesetting.'],
 ['w03-recipe','teahouse.table study','Clean half of a torn game score sheet, faint ruling, a small circular oil stain. A bowl of warm rice, two saucers, vinegar and chili oil. Keep the center of the paper empty for the bilingual recipe overlay.'],
 ['w04-manuscript','study night','Close view of a creased printer page torn across the middle, a narrow strip curled over, tiny thumbprint of black ink. A lightly sketched station kiosk in its margin. Blank space for the actual prose and page number to be added in the app.'],
 ['w04-calendar','study night','A simple paper desk calendar with the Saturday column circled in pen and a new blue pencil block on Sunday morning. Suggest grid lines, leave all numbers and headings blank for app overlays.'],
 ['w05-photo-timer','grandma.table festival','A phone balanced on a rice tin, folded kitchen apron holding it at an angle. Camera lens facing us, bowl of mandarins on the far side of the table. Use the clothing reference for accent colors only.'],
 ['w06-red-boat','grandma.table night','A folded takeaway menu rescued from under a dish rack. On its blank back a tiny ballpoint doodle of a noodle bowl afloat, chopsticks as oars, and a tiny red sailboat towing it. Edges damp, one orange peel nearby.'],
 ['w06-spoon','grandma.table night','A folded takeaway menu rescued from under a dish rack. On its blank back a tiny ballpoint doodle of a noodle bowl afloat, two tiny stick-figure rowers and a ridiculously oversized spoon as the oar. Damp edges, one orange peel nearby.'],
];
for(const [id,refs,brief] of props){
  kit('03-inserts',id,refs.split(' '),`Generate ONE finished 4:3 landscape illustration, at least 2048 × 1536. This is a close-up insert for a first-person visual novel in contemporary Hangzhou.

${brief}

References — {images}. Follow the painted Laoshi art direction, precise fine linework, soft light, natural shadows, warm paper tones, cool reflected color. Any 3D image is a guide to the setting only. Compose a single intimate observation. Keep the entire key object inside the middle 65% with room to crop. No visible player, hands, character portraits, legible text, UI, logos, borders, collage or watermark.`);
}
const cast=[
 ['lin-xia','ning yue','Lin Xia, a young adult Chinese woman, Yue’s childhood friend and a small exhibition organizer. Lively long oval face, deep brown eyes, short inky black bob tucked behind one ear, two amber hairpins on her left, burnt orange work jacket over an ivory crew neck, dark camera strap. Fast, direct and funny.','attentive with one eyebrow lifted / mid-sentence organizing the room / open delighted grin','trying to remember where she put the tape / sudden realization she made a mistake / quiet sincere apology with direct eye contact'],
 ['grandma','yue ning','Yue’s paternal grandmother, Chinese woman in her early seventies, active tea-stall owner and formidable card player. Compact frame, warm cheekbones with age lines, dark sharp eyes, silver hair in a practical low bun, small reading glasses low on her nose, plum quilted jacket and faded blue apron. Make her unmistakably an older adult.','watching closely over glasses / calling across the room / pleased closed-mouth smile','appraising a questionable cup of tea / mock indignation at the score / eyes creased in genuine laughter'],
 ['chen-yutong','ning yue','Chen Yutong, 23, a Chinese architecture student and guitarist. Long dark chestnut braid over her right shoulder, short uneven fringe, olive overshirt over a bone-white tee, pencil behind her left ear. Studious, rounded cheeks, expressive dark eyes.','neutral attentive / explaining a room drawing / delighted at a good recording','listening to a missed note / uncomfortable about singing the last line / relieved half-smile after performing'],
 ['chen-yu','haoran yue','Chen Yu, 23, Chinese architecture student and musician, long angular face, neat short black hair with a low side part, thin oval silver glasses, charcoal chore jacket over muted moss crew neck, small red in-ear monitor cable at collar. Restrained posture and understated gestures.','neutral attentive / explaining a microphone position / small amused smile','listening critically / politely but firmly setting a boundary / visibly relieved after the show']
];
for(const [id,refs,design,a,b] of cast){
 for(const [suffix,expressions] of [['A',a],['B',b]]){
  kit('02-cast',id+'-'+suffix,refs.split(' '),`Produce ONE horizontal 3:2 sprite sheet, 3072 × 2048 or higher. Exactly THREE equal-width columns in ONE row, one waist-up drawing of the SAME person in each. Three faces total. No labels or separators.

${design}

Expressions from LEFT to RIGHT — ${expressions}.

References — {images}. These existing cast members demonstrate Laoshi’s face rendering, eye detail, controlled line weight, soft cel shading and waist-up silhouette. Design a distinct character. ${suffix==='B'?'Continue the approved sheet A for this character. Preserve the exact face, apparent age, proportions, hair, clothes, accessories, color palette and crop.':'Establish the model for both sheets. Keep the head angle and body pose consistent across all three cells.'}

Flat solid #00FF00 chroma green background, no green spill, ground, gradient or shadows behind the figures. Neutral front three-quarter view. Align eyes, shoulders and waist at identical heights. Keep hair completely inside each cell with 6% clearance on top and sides. Arms relaxed close to the torso. No handheld props, cut-off heads, extra people, frames, text, watermarks or scene background.`);
 }
}
const guide=`LAOSHI   /   AUTUMN + WINTER
${entries.length} generation folders. Each folder produces one file.

For each folder, attach its numbered images to Gemini and paste the contents of PROMPT.txt. Send one prompt at a time. Choose the highest image resolution available. Save the original result using the folder name and the original file extension in art-inbox/v2.5/returns/. Keep the references and prompts unchanged.

Suggested order
1. Start with 02-cast. Make A first. Stay in the same conversation for B so Gemini sees the approved A sheet. In a fresh chat attach your A result as well. Each character gets two sheets of three expressions. The volunteer and Yue images show style only.
2. Make 01-backgrounds in order. Keep the same chat for linked locations. Use the approved earlier painting as an extra reference for matching angles or lighting. The Blender previews are for layout only.
3. Make 03-inserts last. Both alternate memories are intentional. The final game chooses which to show.

Continuity pairs
a03-west-lake → a06-lake-rain
a03-noodle-shop → a04-teahouse → a04-arch
a06-bar-scout → w01-setup → both w02-show variants → w02-window-seat
w05-grandma-dinner → w06-kitchen → w06-last-hand
w06-courtyard → w06-fireworks

Keep the protagonist unseen. The story supports four different cast pairs. Use separate sprites for group compositions. Keep the expensive gilt-rimmed cup at Yue’s, the chipped foot on the stall cup and the six-piece celadon gift distinct. The app supplies readable text. Never bake in a translation or subtitle.

Checklist
${entries.map(s=>'[ ] '+s).join('\n')}
`;
writeFileSync(join(root,'START-HERE.txt'),guide);
mkdirSync('art-inbox/v2.5/returns',{recursive:true});
console.log('Prepared',entries.length,'folders');
