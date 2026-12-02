INSERT INTO llm_models (model_id, model_class, provider, model_name, model_version, access_type, is_core, in_training) VALUES
('claude-core',   'claude',      'Anthropic', '<nama model>', '<versi dari API>', 'api',   TRUE,  TRUE),
('chatgpt-core',  'chatgpt',     'OpenAI',    '<nama model>', '<versi dari API>', 'api',   TRUE,  TRUE),
('gemini-core',   'gemini',      'Google',    '<nama model>', '<versi dari API>', 'api',   TRUE,  TRUE),
('grok-core',     'grok',        'xAI',       '<nama model>', '<versi dari API>', 'api',   TRUE,  TRUE),
('deepseek-core', 'deepseek',    'DeepSeek',  '<nama model>', '<versi dari API>', 'api',   TRUE,  TRUE),
('llama-ow',      'open_weight', 'Meta',      '<nama model>', '<versi bobot>',    'local', FALSE, TRUE),
('qwen-ow',       'open_weight', 'Alibaba',   '<nama model>', '<versi bobot>',    'local', FALSE, TRUE),
('mistral-d7',    'unknown',     'Mistral',   '<nama model>', '<versi bobot>',    'local', FALSE, FALSE);
