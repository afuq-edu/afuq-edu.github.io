begin;

-- Restrict both the overview and the lesson drill-down to the current bank.
create or replace function ufuq.subjects80(uid uuid,grade80 int)
returns jsonb language sql stable set search_path='' as $$
with bank as (
  select c.s,c.nm,c.pos,c.unitno,c.k,c.t,c.n,
         count(p.idx) as seen, count(*) filter(where p.ok) as good
  from ufuq.cat80 c
  left join ufuq.progress80 p on p.student=uid and p.k=c.k and p.idx>=0
    and (case when c.eligible is null then p.idx<c.n else p.idx=any(c.eligible) end)
  where c.g=grade80
  group by c.k
), subjects as (
  select s,max(nm) as nm,min(pos) as pos,sum(seen) as seen,sum(good) as good,
    count(*) filter(where unitno>=0) as lessons,
    count(*) filter(where unitno>=0 and seen>0) as covered,
    count(*) filter(where unitno>=0 and n>0 and seen=n) as finished,
    sum(n) filter(where unitno>=0) as exercises,
    sum(seen) filter(where unitno>=0) as answered,
    (array_agg(t order by good::numeric/nullif(seen,0),pos)
      filter(where unitno>=0 and seen>0 and good*5<seen*4))[1:3] as weak,
    (array_agg(k order by good::numeric/nullif(seen,0),pos)
      filter(where unitno>=0 and seen>0 and good*5<seen*4))[1:3] as weakids,
    (array_agg(k order by pos) filter(where unitno>=0 and seen=0))[1:2] as fresh
  from bank group by s
), scenes as (
  select split_part(c.k,'-',2) as s,count(*) as required,count(r.score) as finished_scenes,
    coalesce(sum(case when r.score is not null then
      case when p.seen=5 then p.good else r.score end end),0) as scene_good
  from ufuq.scene_catalog c
  left join ufuq.scene_runs r on r.student=uid and r.k=c.k and r.done is not null
  left join lateral (
    select count(*) as seen,count(*) filter(where ok) as good
    from ufuq.progress80 where student=uid and k=c.k and idx between 0 and 4
  ) p on r.score is not null
  where c.g=grade80 group by 1
), totals as (
  select b.*,coalesce(required,0) as scene_total,coalesce(finished_scenes,0) as scene_done,
    seen+5*coalesce(finished_scenes,0) as attempts,good+coalesce(scene_good,0) as correct
  from subjects b left join scenes using(s)
)
select coalesce(jsonb_agg(jsonb_build_object(
  's',s,'name',nm,'correct',correct,'wrong',attempts-correct,
  'lessons',lessons,'covered',covered,'finished',finished,
  'exercises',exercises,'answered',answered,'scene_total',scene_total,'scene_done',scene_done,
  'sample',floor(100.0*finished/nullif(lessons,0)),
  'readiness',case when lessons>0 and finished=lessons and exercises=answered
    and scene_total>0 and scene_done=scene_total then
      case when correct=attempts then 100 else least(99,round(100.0*correct/nullif(attempts,0))) end
    end,
  'weak',coalesce(weak,'{}'),'weakids',coalesce(weakids,'{}'),'fresh',coalesce(fresh,'{}')
) order by pos),'[]'::jsonb) from totals
$$;

do $patch$
declare
  body text := pg_get_functiondef('public.ufuq_ex_hub80(text)'::regprocedure);
  original text := 'from ufuq.progress80 where student=u and k=c.k) r';
  replacement text := 'from ufuq.progress80 where student=u and k=c.k and idx>=0 and (case when c.eligible is null then idx<c.n else idx=any(c.eligible) end)) r';
begin
  if strpos(body,original)>0 then
    execute replace(body,original,replacement);
  elsif strpos(body,replacement)=0 then
    raise exception 'Unexpected lesson query';
  end if;
end $patch$;

commit;
select strpos(pg_get_functiondef('ufuq.subjects80(uuid,int)'::regprocedure),'scene_done=scene_total')>0 as all_scenes,
       strpos(pg_get_functiondef('ufuq.subjects80(uuid,int)'::regprocedure),'finished=lessons and exercises=answered')>0 as all_exercises,
       (select count(*) from ufuq.scene_catalog) as scenes,
       (select sum(n) from ufuq.cat80 where unitno>=0) as exercises;
