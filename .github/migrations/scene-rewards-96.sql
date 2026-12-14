do $patch$
declare
  body text := pg_get_functiondef('public.ufuq_ex_studio73(text,integer,integer[],uuid)'::regprocedure);
  old_rule text := 'pts:=case when r.done is null then 150 - 20 * (5 - correct) else 20 end;';
  new_rule text := 'pts:=case when r.done is null then 200 - 20 * (5 - correct) else 20 end;';
begin
  if strpos(body, old_rule) > 0 then
    execute replace(body, old_rule, new_rule);
  elsif strpos(body, new_rule) = 0 then
    raise exception 'Unrecognized scene scoring rule';
  end if;
end $patch$;

select strpos(pg_get_functiondef('public.ufuq_ex_studio73(text,integer,integer[],uuid)'::regprocedure),'then 200 - 20 * (5 - correct) else 20 end;')>0 as scene_200;
