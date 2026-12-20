-- Four desk items left the shop. Their owners get back the coins they paid.
insert into public.reward_ledger (user_id, ref_key, reason, coins)
select user_id, 'refund:' || substr(ref_key, 5), 'Refund for a retired desk item', -coins
  from public.reward_ledger
 where ref_key in ('buy:desk-teapot', 'buy:desk-brushes', 'buy:desk-radio', 'buy:desk-cat')
on conflict (user_id, ref_key) do nothing;

delete from public.unlocks
 where item_id in ('desk-teapot', 'desk-brushes', 'desk-radio', 'desk-cat');

update public.profiles
   set settings = settings || '{"desk": "none"}'::jsonb
 where settings ->> 'desk' in ('teapot', 'brushes', 'radio', 'cat');
