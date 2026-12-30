insert into app_profiles (
    id,
    display_name,
    target_band,
    daily_word_goal,
    daily_article_goal
)
values (
    '00000000-0000-0000-0000-000000000000',
    'Personal learner',
    8.5,
    10,
    1
)
on conflict (id) do update set
    display_name = excluded.display_name,
    target_band = excluded.target_band,
    daily_word_goal = excluded.daily_word_goal,
    daily_article_goal = excluded.daily_article_goal;
