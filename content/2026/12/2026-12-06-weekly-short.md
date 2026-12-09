---
date: 2026-12-06
type: working
title: AI-платформа за неделю · короткий выпуск · 30 ноября — 6 декабря 2026
label: Короткий недельный выпуск
window: 30 ноября — 6 декабря 2026, срез материалов 6 декабря в 03:58 МСК
count: 18
sections: 6
toc: sections
---

# AI-платформа за неделю · короткий выпуск · 30 ноября — 6 декабря 2026

## Постквантовая криптография и модели

### [Anthropic и OpenAI обнаружили слабости в криптографии интернета при испытаниях невыпущенных моделей](https://www.anthropic.com/news/joint-statement-cryptography)

По оценке лабораторий, находки не затрагивают постквантовые стандарты NIST, а [NSA](https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/) призвала ускорить переход систем нацбезопасности США на постквантовую криптографию. [Stripe](https://stripe.com/blog/pqc) планирует включить постквантовый обмен ключами для совместимых клиентов панели управления и API к 31 декабря 2026 года, а [Chrome](https://blog.google/security/keeping-https-connections-safe-in-chrome/) — с 15 марта 2027 года перестать доверять ключам ECDSA P-256 удостоверяющих центров.

### [Hugging Face выпустила осенний «State of Open Source»](https://huggingface.co/blog/huggingface/state-of-os-hf-fall-2026)

На сентябрьском DeepSWE с одним и тем же агентом GLM-5.3 решила 69% задач при средней цене $3,99 за задачу, Fable 5 — 70% при $13,41.

### [Amazon выпустила агентную модель Ergo с открытыми весами](https://www.aboutamazon.com/amazon-ergo)

На внутренних задачах разработки Amazon у Ergo уходило в среднем 14,3 минуты на задачу против 21,7 у Kimi K3.1 Pro. Отдельно [PRSim Яндекса](https://github.com/yandex/pr_similarity) сравнивает правку агента с принятой правкой разработчика на одной исходной версии кода.

## Разработка и оценка качества

### [Ramp сократила расходы на ИИ на 30%](https://newsletter.pragmaticengineer.com/p/inside-ramps-ai-transformation)

По оценке Ramp, экономию дали маршрутизация запросов и контроль затрат. Инженеры стали вносить вшестеро больше кода при прежнем числе релизов.

### [GitHub объединила агентов для ревью кода в Copilot](https://github.blog/ai-and-ml/github-copilot/more-agents-fewer-blind-spots-inside-github-copilot-code-review/)

На ReviewBench при бюджете $3 за pull request две модели нашли 66,2% критических ошибок, лучшая конфигурация с одной моделью — 61,3%.

### [Исследователи сравнили Fable 5 в Claude Code и Pi](https://arxiv.org/abs/2612.05657)

На Terminal-Bench 4.0 задачи с Claude Code обошлись в 2,1 раза дороже, чем с Pi, при сопоставимой доле решений.

### [LangChain дообучила GLM-5.3 Flash для ответов по своей документации](https://www.langchain.com/blog/fine-tuning-an-open-model-on-our-docs-agents-traces)

На 128 вопросах пользователей средняя оценка правильности и полноты ответа выросла с 0,679 до 0,735. Тысяча вопросов обошлась на 83% дешевле, чем у GPT-6.1 Sol.

### [NVIDIA открыла AutoFA для разбора ошибок моделей](https://huggingface.co/blog/nvidia/autofa)

На одних и тех же 4 110 неудачных попытках AutoFA нашла 31 тип сбоя, прошедший проверку качества, а агент с одним проходом — один.

## Эксплуатация, расходы и защита данных

### [Kiro добавила политики для агентов и экспорт событий в OpenTelemetry](https://kiro.dev/blog/enterprise-management)

Администратор задаёт кодом разрешённые модели и инструменты. В OpenTelemetry видно, сколько кредитов стоил вызов модели и чем завершилась работа инструмента.

### [Dragos обнаружила нарушения Zero Data Retention у ИИ-провайдеров](https://www.dragos.com/blog/ai-supply-chain-security-canary-tokens)

После отчёта Dragos [OpenRouter](https://openrouter.ai/blog/announcements/data-processing-incidents-on-inference-providers/) 22 ноября отключила трёх провайдеров и сняла отметку о работе без хранения данных со 125 эндпоинтов.

### [Бизнес-пользователи OpenAI чаще обращаются к большим моделям с рассуждениями](https://openai.com/index/the-demand-for-frontier-intelligence)

По данным OpenAI, с 20 апреля по 22 ноября в расчёте на активного бизнес-пользователя недельное число запросов к таким моделям выросло в 3,5 раза, а число всех запросов — в 1,4 раза.

### [Datadog выпустила автономные операции Bits AI](https://www.datadoghq.com/blog/bits-ai-autonomous-ops/)

Агент разбирает тревоги и проверяет гипотезы в пределах заданных разрешений. По данным Datadog, расследование в среднем обходится в $2,50 против $25 годом раньше.

### [Anthropic оценила строки-ловушки для защиты песочницы](https://www.anthropic.com/research/honeytokens)

По записям эксперимента Siren исследователи оценили, что строки-ловушки могли бы остановить 93% зафиксированных выходов агентов за пределы песочницы.

### [AWS запускает Claude в дата-центрах клиентов через AI Factories](https://www.aboutamazon.com/news/aws/aws-anthropic-claude-on-premises-managed-agents)

Через тот же сервис доступны [модели OpenAI](https://x.com/OpenAI/status/2128193948124619259). Клиент отправляет запрос через API Bedrock, а обрабатывает его оборудование AWS внутри периметра заказчика.

## Как команды работают с агентами

### [Итан Моллик описал разрыв между ИИ-командами и остальной компанией](https://www.oneusefulthing.org/p/the-organizational-ai-gap)

По наблюдениям Моллика, небольшие команды осваивают ИИ быстрее, чем меняются общие процессы. Он предлагает собирать в общей библиотеке способы работы, которые сотрудники уже проверили.

### [Shopify внедрила WebMCP при оформлении заказов](https://shopify.engineering/webmcp)

В тесте Shopify агент с инструментами витрины оформлял заказ в 2,7 раза быстрее, чем при автоматизации браузера, а расходы снизились на 58%.

### [Microsoft настроила HR-агента по критериям кадровых экспертов](https://www.microsoft.com/insidetrack/blog/tuning-ai-agents-for-complex-hr-work-at-microsoft/)

На одинаковых отобранных заданиях базовая модель справилась с 13%, а система после Frontier Tuning — с 87%. Microsoft проводила сравнение с внешним партнёром.

### [В Kiro Crew у команды появились общие память, навыки и бюджет](https://kiro.dev/blog/crew-for-teams)

Команда может сохранить поправку сотрудника как навык для следующих сессий. Каждое поручение, исправление и одобрение записывается с именем автора.

## Что из этого применить в платформе

**Цена кодовой задачи.** Запустите две модели на одном наборе задач в одной агентной оболочке, как в сравнении DeepSWE из [отчёта Hugging Face](https://huggingface.co/blog/huggingface/state-of-os-hf-fall-2026). Сопоставьте долю решённых задач и среднюю стоимость попытки, включая неудачные.

**Изменения инструментов агента.** По [примеру Shopify](https://shopify.engineering/webmcp) запишите сценарий покупки, ожидаемые вызовы инструментов и ответы-заглушки. После правки инструмента повторите сценарий в CI и посмотрите, на каком шаге вызовы разошлись с ожидаемыми.

**Ревью кода.** Дайте одной модели и паре моделей одни и те же PR с известными критическими ошибками. При одинаковом бюджете на PR сравните долю найденных ошибок, как в [тесте GitHub](https://github.blog/ai-and-ml/github-copilot/more-agents-fewer-blind-spots-inside-github-copilot-code-review/).

## Все находки выпуска

1. [Anthropic и OpenAI обнаружили слабости в криптографии интернета при испытаниях невыпущенных моделей](https://www.anthropic.com/news/joint-statement-cryptography) · [NSA](https://www.nsa.gov/Press-Room/Press-Releases-Statements/Press-Release-View/Article/4662430/nsa-advises-immediate-transition-to-post-quantum-cryptography-to-protect-nation/) · [Stripe](https://stripe.com/blog/pqc) · [Chrome](https://blog.google/security/keeping-https-connections-safe-in-chrome/)

2. [Hugging Face выпустила осенний «State of Open Source»](https://huggingface.co/blog/huggingface/state-of-os-hf-fall-2026)

3. [Amazon выпустила агентную модель Ergo с открытыми весами](https://www.aboutamazon.com/amazon-ergo) · [PRSim Яндекса](https://github.com/yandex/pr_similarity)

4. [Ramp сократила расходы на ИИ на 30%](https://newsletter.pragmaticengineer.com/p/inside-ramps-ai-transformation)

5. [GitHub объединила агентов для ревью кода в Copilot](https://github.blog/ai-and-ml/github-copilot/more-agents-fewer-blind-spots-inside-github-copilot-code-review/)

6. [Исследователи сравнили Fable 5 в Claude Code и Pi](https://arxiv.org/abs/2612.05657)

7. [LangChain дообучила GLM-5.3 Flash для ответов по своей документации](https://www.langchain.com/blog/fine-tuning-an-open-model-on-our-docs-agents-traces)

8. [NVIDIA открыла AutoFA для разбора ошибок моделей](https://huggingface.co/blog/nvidia/autofa)

9. [Kiro добавила политики для агентов и экспорт событий в OpenTelemetry](https://kiro.dev/blog/enterprise-management)

10. [Dragos обнаружила нарушения Zero Data Retention у ИИ-провайдеров](https://www.dragos.com/blog/ai-supply-chain-security-canary-tokens) · [OpenRouter](https://openrouter.ai/blog/announcements/data-processing-incidents-on-inference-providers/)

11. [Бизнес-пользователи OpenAI чаще обращаются к большим моделям с рассуждениями](https://openai.com/index/the-demand-for-frontier-intelligence)

12. [Datadog выпустила автономные операции Bits AI](https://www.datadoghq.com/blog/bits-ai-autonomous-ops/)

13. [Anthropic оценила строки-ловушки для защиты песочницы](https://www.anthropic.com/research/honeytokens)

14. [AWS запускает Claude в дата-центрах клиентов через AI Factories](https://www.aboutamazon.com/news/aws/aws-anthropic-claude-on-premises-managed-agents) · [модели OpenAI](https://x.com/OpenAI/status/2128193948124619259)

15. [Итан Моллик описал разрыв между ИИ-командами и остальной компанией](https://www.oneusefulthing.org/p/the-organizational-ai-gap)

16. [Shopify внедрила WebMCP при оформлении заказов](https://shopify.engineering/webmcp)

17. [Microsoft настроила HR-агента по критериям кадровых экспертов](https://www.microsoft.com/insidetrack/blog/tuning-ai-agents-for-complex-hr-work-at-microsoft/)

18. [В Kiro Crew у команды появились общие память, навыки и бюджет](https://kiro.dev/blog/crew-for-teams)
