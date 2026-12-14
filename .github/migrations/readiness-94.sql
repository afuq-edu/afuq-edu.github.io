-- Update the shared student and guardian measure, keeping the existing coverage counts.
do $patch$
declare
  body text := pg_get_functiondef('ufuq.subjects80(uuid,int)'::regprocedure);
  old_rule text := $old$case when lessons>0 and finished=lessons and exercises=answered
    and scene_total>0 and scene_done=scene_total then
      case when correct=attempts then 100 else least(99,round(100.0*correct/nullif(attempts,0))) end
    end$old$;
  new_rule text := $new$round(100.0 * (
      coalesce(answered::numeric/nullif(exercises,0),0) +
      coalesce(scene_done::numeric/nullif(scene_total,0),0)
    ) / greatest(1,(exercises>0)::int + (scene_total>0)::int), 5)$new$;
begin
  if strpos(body,old_rule)>0 then
    execute replace(body,old_rule,new_rule);
  elsif strpos(body,new_rule)=0 then
    raise exception 'Unexpected readiness calculation';
  end if;
end $patch$;

select count(*) as subjects, count(*) filter(where (r->>'readiness')::numeric=0) as start_at_zero
from generate_series(5,12) g cross join lateral jsonb_array_elements(ufuq.subjects80(null::uuid,g)) r;
