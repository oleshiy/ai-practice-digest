"""Offline regression checks for archive topics and unambiguous mentions."""
import unittest

from generator.build import EDITIONS, ROOT
from generator.kb_archive import stories
from generator.kb_topics import classify
from generator.knowledge import load_nodes


def targets(title, text='', section='', urls=()):
    return {key for _, key in classify(title, text, section, list(urls))}


class ArchiveTopics(unittest.TestCase):
    def test_december_15_published_stories(self):
        edition = next(e for e in EDITIONS if e['slug'] == '2026-12-15-daily')
        records = stories(edition)

        def links(prefix):
            story, = (i for i in records if i.title.startswith(prefix))
            return targets(story.title, story.text, story.section)

        self.assertEqual(links('Netflix передала'), {'netflix', 'security', 'agent-security-identity'})
        self.assertEqual(links('Как Netflix записывает'), {'netflix', 'observability'})
        self.assertEqual(links('Как Datadog AI Guard'),
                         {'datadog', 'ai-guard', 'security', 'agent-security-identity'})
        self.assertLessEqual({'google', 'gemini-decision-2', 'decision-models'},
                             links('Google выпустила Gemini Decision 2'))
        self.assertLessEqual({'nvidia', 'decision-models', 'nemotron-3-5-decision'},
                             links('NVIDIA выпустила Nemotron 3.5 Decision'))
        self.assertEqual(links('NVIDIA выпустила Kumo-Labs'), {'nvidia', 'data'})
        self.assertNotIn('fable', links('Claude Fable 5.2'))
        self.assertNotIn('tb4', links('GitHub и Microsoft оценили'))

    def test_versioned_names(self):
        self.assertEqual(targets('GPT‑5.6 Luna, GPT-6 Sol и Claude Fable 5.'), {'luna', 'gpt-6-sol', 'fable'})
        self.assertEqual(targets('Opus 5.5, Opus 4.8, Claude Sonnet 4.6 и Haiku 4.5'),
                         {'opus55', 'opus48', 'sonnet', 'haiku'})
        self.assertEqual(targets('SWE-bench Lite, Terminal-Bench 4.0, Terminal-Bench 2.0'),
                         {'software-development', 'benchmarks', 'swe', 'tb4', 'tb2'})
        self.assertEqual(targets('GPT-6.1 Sol, Luna, Opus 5, Kimi K3.1, Sonnet 5.5 и Fable 5.2'), set())
        self.assertEqual(targets('SWE-bench Verified, Terminal-Bench 4.1 и Terminal-Bench Science'),
                         {'software-development', 'benchmarks'})

    def test_mentions_not_inferences(self):
        self.assertEqual(classify('Claude Code', 'Claude Code и Codex', '', ['https://openai.com/']),
                         [['Упоминает', 'claude-code'], ['Упоминает', 'codex']])
        self.assertEqual(targets('Pi и Codex'), {'pi', 'codex'})
        self.assertEqual(targets('Агент на Raspberry Pi и Pi API'), set())
        self.assertEqual(targets('Meta-Harness и технический writer', 'https://google.com/nvidia'),
                         set())
        self.assertEqual(targets('LangSmith Chat и Claude'), set())

    def test_agent_practices_are_independent(self):
        for example, expected in (
                ('SKILL.md', {'skills'}), ('Плагин Superpowers', {'skills'}),
                ('Навыки для агентов', {'skills'}), ('Model Context Protocol', {'mcp'}),
                ('MCP Gateway', {'mcp'}), ('Агентная обвязка', {'harness'}),
                ('HarnessTax', {'harness'}), ('Обвязка агента', {'harness'}),
                ('Вызов инструмента', {'tools-and-skills'}),
                ('Агент загрузил SKILL.md через MCP-сервер', {'skills', 'mcp'})):
            with self.subTest(example=example):
                self.assertEqual(targets(example), expected)

        for example in ('Навыки сотрудников', 'Без навыков разработки', 'Навыки движения робота',
                        'WebMCP', 'Услуга доступна через API или MCP.', 'Оболочка вируса',
                        'Получить оболочку сервера', 'Тестовая обвязка', 'Агент пишет fuzzing harness',
                        'Фаззинг-обвязки', 'https://example.org/harness/skills/mcp/'):
            with self.subTest(example=example):
                self.assertFalse(targets('Обзор', example) & {'skills', 'mcp', 'harness'})

    def test_no_generic_fallback(self):
        self.assertEqual(targets('Агент принял решение', 'Тест, данные и память', 'Опыт компаний'), set())
        self.assertEqual(targets('Компания открыла платформу вывода моделей'), set())
        self.assertEqual(targets('Google открыла доступ к агенту'), {'google'})
        self.assertEqual(targets('Роли для сервиса', section='Безопасность'), {'security'})

    def test_all_topics_have_explicit_signals(self):
        examples = {
            'open-models': 'Открытые веса', 'model-selection': 'Выбор модели',
            'decision-models': 'Модели принятия решений', 'data': 'Разметка данных',
            'skills': 'Agent Skills', 'mcp': 'MCP-сервер', 'harness': 'Оболочка агента',
            'agent-runtime': 'Координация агентов', 'tools-and-skills': 'Вызов инструмента',
            'context-and-memory': 'Сжатие контекста', 'infrastructure': 'Инференс',
            'observability': 'Трассировка', 'security': 'Конфиденциальность',
            'agent-security-identity': 'Полномочия агента', 'costs': 'Расход токенов',
            'evaluation': 'Критерии успеха', 'benchmarks': 'Бенчмарки',
            'software-development': 'Ревью кода', 'adoption': 'Внедрение ИИ',
        }
        self.assertEqual(set(examples), {k for k, n in load_nodes(ROOT).items() if n['kind'] == 'topic'})
        for topic, example in examples.items():
            with self.subTest(topic=topic):
                self.assertEqual(classify(example, '', '', []), [['Относится к теме', topic]])
