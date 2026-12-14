-- Scenario pools for topic chats. Seed rows are shared (user_id is null);
-- generated and custom scenarios belong to one user. At least 8 seed
-- scenarios exist for each fixed topic category.
create table if not exists public.chat_scenarios (
    id uuid primary key default gen_random_uuid(),
    user_id uuid references auth.users (id) on delete cascade,
    category text not null,
    setting text not null,
    laoshi_role text not null,
    user_role text not null,
    goal text not null,
    key_words jsonb not null default '[]'::jsonb,
    hsk_band smallint not null default 1 check (hsk_band between 1 and 7),
    source text not null default 'seed' check (source in ('seed', 'generated', 'custom')),
    created_at timestamptz not null default now()
);
create index if not exists chat_scenarios_category_idx
    on public.chat_scenarios (category, hsk_band);
create index if not exists chat_scenarios_user_idx
    on public.chat_scenarios (user_id, category);

alter table public.chat_scenarios enable row level security;
drop policy if exists chat_scenarios_read on public.chat_scenarios;
create policy chat_scenarios_read on public.chat_scenarios
    for select to authenticated
    using (user_id is null or user_id = (select auth.uid()));
drop policy if exists chat_scenarios_own on public.chat_scenarios;
create policy chat_scenarios_own on public.chat_scenarios
    for all to authenticated
    using (user_id = (select auth.uid()))
    with check (user_id = (select auth.uid()));
grant select, insert, update, delete on public.chat_scenarios to authenticated;

insert into public.chat_scenarios
    (category, setting, laoshi_role, user_role, goal, key_words, hsk_band, source)
values
    -- Daily vocabulary
    ('daily', 'Morning routine at home', 'roommate', 'roommate', 'Talk about your morning and agree on breakfast', '["早上","起床","早饭","咖啡"]'::jsonb, 1, 'seed'),
    ('daily', 'At the supermarket', 'shop assistant', 'shopper', 'Find three items and ask how much they cost', '["超市","买","多少钱","水果"]'::jsonb, 1, 'seed'),
    ('daily', 'Making weekend plans', 'friend', 'friend', 'Plan something to do on Saturday together', '["周末","去","公园","一起"]'::jsonb, 1, 'seed'),
    ('daily', 'Rent and bills', 'landlord', 'tenant', 'Ask about rent, water and electricity', '["房租","水","电","每个月"]'::jsonb, 1, 'seed'),
    ('daily', 'At the doctor', 'nurse', 'patient', 'Describe how you feel and make an appointment', '["医生","发烧","药","今天"]'::jsonb, 1, 'seed'),
    ('daily', 'A birthday party', 'friend', 'friend', 'Choose a cake and a present for a friend', '["生日","蛋糕","礼物","晚上"]'::jsonb, 1, 'seed'),
    ('daily', 'Weather and clothes', 'friend', 'friend', 'Choose clothes for tomorrow''s weather', '["天气","冷","衣服","雨"]'::jsonb, 1, 'seed'),
    ('daily', 'A phone call home', 'parent', 'child', 'Tell your family about your week', '["妈妈","工作","周末","回家"]'::jsonb, 1, 'seed'),
    -- Technology
    ('technology', 'At a phone shop', 'salesperson', 'customer', 'Compare two phones and ask about the price', '["手机","多少钱","便宜","充电"]'::jsonb, 1, 'seed'),
    ('technology', 'Fixing a friend''s wifi', 'friend', 'helper', 'Find out why the wifi is slow and fix it', '["网络","电脑","密码","快"]'::jsonb, 1, 'seed'),
    ('technology', 'Talking about a new game', 'friend', 'friend', 'Describe a new game and invite your friend to play', '["游戏","玩","喜欢","一起"]'::jsonb, 1, 'seed'),
    ('technology', 'A classmate asks about your computer', 'classmate', 'student', 'Explain what you use your computer for', '["电脑","学习","上网","写"]'::jsonb, 1, 'seed'),
    ('technology', 'Buying headphones', 'shop assistant', 'customer', 'Choose headphones for music and calls', '["耳机","听","音乐","贵"]'::jsonb, 1, 'seed'),
    ('technology', 'Comparing translation apps', 'colleague', 'colleague', 'Choose the app that is easier to use', '["软件","翻译","方便","试"]'::jsonb, 1, 'seed'),
    ('technology', 'Joining an online class', 'teacher', 'student', 'Ask how to join the class and turn on the video', '["上网课","老师","看","说话"]'::jsonb, 1, 'seed'),
    ('technology', 'Choosing a phone plan', 'salesperson', 'customer', 'Pick a data plan that fits your month', '["流量","每个月","优惠","网"]'::jsonb, 1, 'seed'),
    -- Food
    ('food', 'Ordering at a noodle shop', 'waiter', 'customer', 'Order a bowl of noodles and ask for the bill', '["面条","碗","买单","多少钱"]'::jsonb, 1, 'seed'),
    ('food', 'Buying fruit at a market', 'seller', 'customer', 'Haggle a little and buy some fruit', '["水果","苹果","斤","便宜"]'::jsonb, 1, 'seed'),
    ('food', 'Making dumplings with a friend', 'friend', 'friend', 'Make dumplings together and talk through the steps', '["饺子","包","好吃","一起"]'::jsonb, 1, 'seed'),
    ('food', 'Choosing a restaurant for a group', 'organiser', 'friend', 'Find a restaurant that works for everyone', '["餐厅","菜","辣","订"]'::jsonb, 1, 'seed'),
    ('food', 'A classmate asks what you ate today', 'classmate', 'student', 'Say what you ate and whether it was good', '["今天","吃","早饭","好吃"]'::jsonb, 1, 'seed'),
    ('food', 'Ordering tea and snacks', 'cafe worker', 'customer', 'Order tea and ask about the snacks', '["茶","点","甜","老板"]'::jsonb, 1, 'seed'),
    ('food', 'At a hot pot table', 'friend', 'friend', 'Choose a broth and the things to cook', '["火锅","辣","菜","汤"]'::jsonb, 1, 'seed'),
    ('food', 'Returning a wrong order', 'waiter', 'customer', 'Politely fix a dish that came out wrong', '["服务员","错","换","谢谢"]'::jsonb, 1, 'seed'),
    -- Travel
    ('travel', 'At the train station', 'ticket clerk', 'traveler', 'Buy a train ticket and find the platform', '["火车","票","几号","站"]'::jsonb, 1, 'seed'),
    ('travel', 'Checking into a hotel', 'receptionist', 'guest', 'Check in and ask how many nights you are staying', '["酒店","房间","住","几晚"]'::jsonb, 1, 'seed'),
    ('travel', 'Asking for directions', 'local', 'tourist', 'Ask how to get to the subway and how far it is', '["怎么走","地铁","远","左"]'::jsonb, 1, 'seed'),
    ('travel', 'Ordering food on a train', 'attendant', 'passenger', 'Order a meal and some water on the train', '["火车","饭","水","多少钱"]'::jsonb, 1, 'seed'),
    ('travel', 'Booking a taxi', 'driver', 'passenger', 'Get to the airport and ask how long it takes', '["出租车","机场","多久","多少钱"]'::jsonb, 1, 'seed'),
    ('travel', 'At the airport', 'airline staff', 'passenger', 'Show your passport and check in your bag', '["飞机","护照","行李","几点"]'::jsonb, 1, 'seed'),
    ('travel', 'Visiting a museum', 'guide', 'visitor', 'Buy a ticket and choose what to see first', '["博物馆","门票","看","里面"]'::jsonb, 1, 'seed'),
    ('travel', 'Planning a weekend trip', 'friend', 'friend', 'Pick a place and a hotel for the weekend', '["周末","旅行","酒店","一起"]'::jsonb, 1, 'seed'),
    -- School
    ('school', 'Asking a teacher a question', 'teacher', 'student', 'Ask what a word means and ask the teacher to say it again', '["老师","问题","意思","再说"]'::jsonb, 1, 'seed'),
    ('school', 'Borrowing a classmate''s notes', 'classmate', 'student', 'Ask to borrow notes for tomorrow', '["笔记","借","明天","谢谢"]'::jsonb, 1, 'seed'),
    ('school', 'At the library', 'librarian', 'student', 'Ask to borrow a book and when to return it', '["图书馆","书","借","时间"]'::jsonb, 1, 'seed'),
    ('school', 'Missing a class', 'teacher', 'student', 'Explain why you missed class and ask about the homework', '["昨天","课","生病","作业"]'::jsonb, 1, 'seed'),
    ('school', 'Joining a study group', 'classmate', 'student', 'Find a time and place to study together', '["学习","一起","晚上","教室"]'::jsonb, 1, 'seed'),
    ('school', 'Talking about a test', 'classmate', 'student', 'Say how the test was and how you are preparing', '["考试","难","复习","成绩"]'::jsonb, 1, 'seed'),
    ('school', 'Choosing a course', 'school staff', 'student', 'Ask about course times and pick one', '["课程","选","时间","老师"]'::jsonb, 1, 'seed'),
    ('school', 'Signing up for a club', 'club member', 'student', 'Ask about the club and sign up for an activity', '["社团","加入","活动","周末"]'::jsonb, 1, 'seed');
