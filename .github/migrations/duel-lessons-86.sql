begin;
alter table ufuq.duel80 add column if not exists guest_scene text references ufuq.scene_catalog(k);
create table if not exists ufuq.duel_lesson86(
 student uuid not null references ufuq.ex_profiles(id) on delete cascade,
 contest integer not null,scene text not null references ufuq.scene_catalog(k),
 uses smallint not null check(uses between 1 and 3),primary key(student,contest,scene)
);
alter table ufuq.duel_lesson86 enable row level security;
revoke all on ufuq.duel_lesson86 from public,anon,authenticated;
create or replace function ufuq.duel_limits86(player uuid,competition integer) returns jsonb
language sql stable set search_path='' as $$
 select coalesce(jsonb_object_agg(scene,uses),'{}'::jsonb) from ufuq.duel_lesson86 where student=player and contest=competition
$$;
revoke all on function ufuq.duel_limits86(uuid,integer) from public,anon,authenticated;
create or replace function public.ufuq_ex_duel80(p_op text default 'room', p_match uuid default null,
 p_peer text default null,p_subject text default null,p_index integer default null,p_choice integer default null)
returns jsonb language plpgsql security definer set search_path='' as $$
declare
 uid uuid:=auth.uid(); other_id uuid; me ufuq.ex_profiles; peer ufuq.ex_profiles; d ufuq.duel80;
 lesson ufuq.scene_catalog; hosting boolean; mine int[]; theirs int[]; my_score int; their_score int;
 answer_ok boolean; stamp timestamptz:=clock_timestamp(); day_om date:=(stamp at time zone 'Asia/Muscat')::date;
 selected text; own_key text; contest_key integer; result jsonb; online jsonb; recent jsonb; paid int:=0; win_id uuid; target_day date;
begin
 select * into me from ufuq.ex_profiles where id=uid;
 if me.id is null or ufuq.active80(me) is not true then raise exception 'not_active';end if;
 if p_op is null or p_op not in ('pulse','room','invite','poll','accept','decline','cancel','ready','answer') then raise exception 'bad_op';end if;
 select coalesce((select c.id from ufuq.ex_contest c where c.starts_at<=stamp order by c.starts_at desc limit 1),0) into contest_key;
 if p_op='invite' then
  select p.id into other_id from ufuq.ex_profiles p join ufuq.ex_online o on o.student=p.id
  where p.id<>uid and o.seen>stamp-interval '75 seconds'
    and md5(p.id::text||day_om::text)=p_peer and ufuq.active80(p);
  if other_id is null then raise exception 'peer_offline';end if;
  -- Lock profiles in one order to serialize cross-invites without exposing account IDs.
  perform 1 from ufuq.ex_profiles p where p.id in (uid,other_id) order by p.id for update;
  stamp:=clock_timestamp();
  if (select count(*) from ufuq.ex_profiles p where p.id in(uid,other_id) and ufuq.active80(p))<>2 then raise exception 'peer_offline';end if;
  if exists(select 1 from ufuq.duel80 m where (m.host in (uid,other_id) or m.guest in (uid,other_id))
      and m.phase in ('invite','load','play') and m.until_at>stamp) then raise exception 'duel_busy';end if;
  if exists(select 1 from ufuq.duel80 m where m.host=uid and m.guest=other_id and m.created>stamp-interval '1 minute')
    or (select count(*) from ufuq.duel80 m where m.host=uid and m.created>stamp-interval '1 minute')>=3 then raise exception 'duel_wait';end if;
  select c.k into selected from ufuq.scene_catalog c where c.g=me.grade and c.k=p_subject and length(c.answers)=5 and length(c.widths)=5;
  if selected is null then raise exception 'duel_subject';end if;
  if exists(select 1 from ufuq.duel_lesson86 u join ufuq.ex_profiles p on p.id=u.student
    where u.contest=contest_key and u.scene=selected and u.uses>=3 and (p.id=uid or (p.id=other_id and p.grade=me.grade))) then raise exception 'duel_lesson_limit';end if;
  insert into ufuq.duel80(host,guest,scene,until_at) values(uid,other_id,selected,stamp+interval '60 seconds') returning * into d;
 elsif p_op in ('room','pulse') then
  select * into d from ufuq.duel80 m where (m.host=uid or m.guest=uid) and m.phase in ('invite','load','play')
   order by m.created desc limit 1 for update;
 else
  select * into d from ufuq.duel80 m where m.id=p_match and uid in (m.host,m.guest) for update;
  if not found then raise exception 'no_duel';end if;
 end if;
 if d.id is not null then
  hosting:=d.host=uid;
  other_id:=case when hosting then d.guest else d.host end;
  select * into peer from ufuq.ex_profiles where id=other_id;
  own_key:=case when hosting then d.scene else coalesce(d.guest_scene,d.scene) end;
  select * into lesson from ufuq.scene_catalog where k=own_key;
  stamp:=clock_timestamp();
  if d.phase in ('invite','load') and stamp>=d.until_at then
   update ufuq.duel80 set phase='expired',ended=stamp where id=d.id returning * into d;
  elsif d.phase in ('invite','load','play') and (ufuq.active80(peer) is not true) then
   update ufuq.duel80 set phase='cancelled',ended=stamp where id=d.id returning * into d;
  elsif d.phase='invite' and p_op='accept' and not hosting then
   if me.grade<>peer.grade then
    select c.k into own_key from ufuq.scene_catalog c where c.k=p_subject and c.g=me.grade and length(c.answers)=5 and length(c.widths)=5;
    if own_key is null then raise exception 'duel_subject';end if;
   else
    own_key:=d.scene;
   end if;
   if exists(select 1 from ufuq.duel_lesson86 where student=uid and contest=contest_key and scene=own_key and uses>=3) then raise exception 'duel_lesson_limit';end if;
   select * into lesson from ufuq.scene_catalog where k=own_key;
   update ufuq.duel80 set guest_scene=own_key,phase='load',until_at=stamp+interval '60 seconds' where id=d.id returning * into d;
  elsif d.phase='invite' and p_op='decline' and not hosting then
   update ufuq.duel80 set phase='declined',ended=stamp where id=d.id returning * into d;
  elsif (d.phase='invite' and hosting or d.phase='load') and p_op='cancel' then
   update ufuq.duel80 set phase='cancelled',ended=stamp where id=d.id returning * into d;
  elsif d.phase='load' and p_op='ready' then
   update ufuq.duel80 set ready_h=ready_h or hosting,ready_g=ready_g or not hosting where id=d.id returning * into d;
   if d.ready_h and d.ready_g then
    insert into ufuq.duel_lesson86 as usage(student,contest,scene,uses)
    select player,contest_key,lesson_key,1 from (values(d.host,d.scene),(d.guest,coalesce(d.guest_scene,d.scene))) as players(player,lesson_key) order by player
    on conflict(student,contest,scene) do update set uses=usage.uses+1 where usage.uses<3;
    get diagnostics paid=row_count;
    if paid<>2 then raise exception 'duel_lesson_limit';end if;
    update ufuq.duel80 set phase='play',start_at=stamp+interval '4 seconds',until_at=stamp+interval '124 seconds' where id=d.id returning * into d;
   end if;
  elsif d.phase='play' and p_op='answer' and stamp>=d.start_at and stamp<d.until_at then
   mine:=case when hosting then d.h_ans else d.g_ans end;
   if stamp<d.start_at or p_index is null or p_index<0 or p_index>cardinality(mine) or p_index>4 then raise exception 'duel_order';end if;
   if p_choice is null or p_choice<0 or p_choice>=substr(lesson.widths,p_index+1,1)::int then raise exception 'bad_choice';end if;
   -- A retry of an already answered index is a read, never another attempt.
   if p_index=cardinality(mine) then
    answer_ok:=p_choice=substr(lesson.answers,p_index+1,1)::int;
    if hosting then
     update ufuq.duel80 set h_ans=array_append(h_ans,p_choice),h_score=h_score+answer_ok::int where id=d.id returning * into d;
    else
     update ufuq.duel80 set g_ans=array_append(g_ans,p_choice),g_score=g_score+answer_ok::int where id=d.id returning * into d;
    end if;
    perform ufuq.track80(uid,own_key,p_index,p_choice,answer_ok,'duel');
   end if;
  end if;
  if d.phase='play' and (stamp>=d.until_at or cardinality(d.h_ans)=5 and cardinality(d.g_ans)=5) then
   win_id:=case when d.h_score>d.g_score then d.host when d.h_score<d.g_score then d.guest end;
   if win_id is not null and least(cardinality(d.h_ans),cardinality(d.g_ans))>0
    then
    perform 1 from ufuq.ex_profiles p where p.id=win_id and ufuq.active80(p) for update;
    if found then
     paid:=100;perform ufuq.award80(win_id,paid);
    end if;
   end if;
   update ufuq.duel80 set phase='done',winner=win_id,ended=least(stamp,d.until_at),prize=paid where id=d.id returning * into d;
  end if;
 end if;
 if d.id is null or p_op in ('room','pulse') and d.phase not in ('invite','load','play') then
  if p_op='pulse' then return jsonb_build_object('phase','room');end if;
  select coalesce(jsonb_agg(j),'[]'::jsonb) into online from (
   select jsonb_build_object('name',left(regexp_replace(trim(p.name),'[[:space:]0-9٠-٩@].*$',''),16),'grade',p.grade,'ref',md5(p.id::text||day_om::text)) j
   from ufuq.ex_online o join ufuq.ex_profiles p on p.id=o.student
   where p.id<>uid and o.seen>stamp-interval '75 seconds' and ufuq.active80(p)
    and not exists(select 1 from ufuq.duel80 z where p.id in (z.host,z.guest) and z.phase in ('invite','load','play') and z.until_at>stamp)
   order by o.seen desc  ) s;
  select coalesce(jsonb_agg(j),'[]'::jsonb) into recent from (
   select jsonb_build_object('id',m.id,'name',left(regexp_replace(trim(p.name),'[[:space:]0-9٠-٩@].*$',''),16),'mine',
    case when m.host=uid then m.h_score else m.g_score end,'other',case when m.host=uid then m.g_score else m.h_score end,
    'bonus',case when m.winner=uid then m.prize else 0 end) j
   from ufuq.duel80 m join ufuq.ex_profiles p on p.id=case when m.host=uid then m.guest else m.host end
   where uid in (m.host,m.guest) and m.phase='done' order by m.ended desc limit 4) s;
  return jsonb_build_object('phase','room','online',online,'recent',recent,'limits',ufuq.duel_limits86(uid,contest_key));
 end if;
 mine:=case when hosting then d.h_ans else d.g_ans end;
 theirs:=case when hosting then d.g_ans else d.h_ans end;
 result:=jsonb_build_object('id',d.id,'phase',d.phase,'host',hosting,'peer',left(regexp_replace(trim(peer.name),'[[:space:]0-9٠-٩@].*$',''),16),
  'grade',lesson.g,'lesson_key',own_key,'cross_grade',me.grade<>peer.grade,'subject',split_part(own_key,'-',2),'left_ms',greatest(0,floor(extract(epoch from d.until_at-clock_timestamp())*1000)),
  'delay_ms',greatest(0,floor(extract(epoch from d.start_at-clock_timestamp())*1000)),
  'ready',case when hosting then d.ready_h else d.ready_g end,'n',cardinality(mine),'vs',cardinality(theirs));
 if d.phase='invite' and not hosting then result:=result||jsonb_build_object('limits',ufuq.duel_limits86(uid,contest_key));end if;
 if d.phase in ('load','play','done') then result:=result||jsonb_build_object('scene',own_key);end if;
 if d.phase='done' then
  my_score:=case when hosting then d.h_score else d.g_score end;
  their_score:=case when hosting then d.g_score else d.h_score end;
  result:=result||jsonb_build_object('mine',my_score,'other',their_score,'selected',mine,'keys',string_to_array(lesson.answers,null)::integer[],
   'bonus',case when d.winner=uid then d.prize else 0 end);
 end if;
 return result;
end $$;
commit;
select strpos(prosrc,'track80(uid,own_key')>0 as personal_lesson, strpos(prosrc,'usage.uses<3')>0 as contest_limit, strpos(prosrc,'random()')=0 as fixed_questions from pg_proc where oid='public.ufuq_ex_duel80(text,uuid,text,text,integer,integer)'::regprocedure;
