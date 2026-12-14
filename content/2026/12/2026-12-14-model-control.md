---
date: 2026-12-14
type: working
label: Тематический обзор
title: Усиление контроля над ИИ-моделями. Регулирование, открытые веса и коммерческие лицензии
subtitle: США и Китай, 2 ноября — 14 декабря 2026 года
window: 2026-11-02..2026-12-14
toc: sections
heading_ids: 22,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21
---

# Усиление контроля над ИИ-моделями. Регулирование, открытые веса и коммерческие лицензии

## TL;DR

**США и Китай, 2 ноября — 14 декабря 2026 года**

- В день выпуска модель не всегда можно запустить на своих серверах. Веса четырёх китайских моделей пришлось ждать от 10 дней до трёх с половиной недель.
- Лицензии тоже меняются. Для коммерческого использования GLM-5.3 некоторым компаниям нужна проверка у разработчика, а для Step 5 Preview — отдельный договор.
- В США предлагают проверять передовые модели до выпуска и регистрировать тех, кто скачивает отдельные иностранные модели. Пока это проекты.

## Китай и открытые веса

### [Веса Kimi K3, Kimi K3.1 Pro, GLM-5.3 и Step 5 Preview стали доступны с задержкой](https://ashutoshai.com/ai-compass/2026/12/11/artificial-analysis-china-open-weights-report/)

[Z.ai](https://z.ai/blog/glm-5.4) планирует открыть веса GLM-5.4 после доработки защиты, [MiniMax](https://www.minimax.io/blog/m4) — веса M4 после проверок безопасности. Дат пока нет.

### [DeepSeek отдельно решает, запускать ли сервис и публиковать ли веса](https://fe-static.deepseek.com/chat/transparency/b1175a43248a48eecf814aea5f31a97ee12a229b3f11fc782d68e3d89424752e.pdf#page=10)

Веса [V4.1 Flash](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash/blob/main/LICENSE) компания сразу опубликовала под лицензией MIT.

## Коммерческие лицензии

### [Для GLM-5.3 Z.ai ввела проверку безопасности](https://huggingface.co/zai-org/GLM-5.3/blob/main/LICENSE)

Проверка нужна перед коммерческим запуском при двух условиях. Хотя бы одна компания в группе предоставляет доступ к моделям как услугу, а выручка группы превышает $10 млрд за любые 12 месяцев подряд. У [GLM-5.2](https://huggingface.co/zai-org/GLM-5.2/blob/main/LICENSE) такого условия нет.

### [Для MiniMax M3 важна выручка продуктов на базе модели](https://huggingface.co/MiniMaxAI/MiniMax-M3/blob/main/LICENSE)

До $20 млн в год включительно достаточно разового уведомления. Если продукты и услуги на базе M3 приносят больше, нужно заранее получить письменное разрешение. В обоих случаях обязательна пометка «Built with MiniMax M3».

### [Step 5 Preview можно использовать внутри компании без отдельного договора](https://huggingface.co/stepfun-ai/Step-5-Preview/blob/main/LICENSE.txt)

У сторонних пользователей не должно быть доступа даже к ответам модели. Если хотя бы одна компания в группе предоставляет доступ к модели как услугу, порог для всей группы — $20 млн выручки за любые 12 месяцев подряд. При превышении порога для коммерческого использования нужен договор.

## Предложения в США

### [Авторы TRACE Act предлагают регистрировать тех, кто публикует и скачивает отдельные иностранные модели](https://www.govinfo.gov/content/pkg/BILLS-119hr11301ih/pdf/BILLS-119hr11301ih.pdf)

### [По проекту SAFE AI Act замечания проверяющих могут задержать публикацию весов](https://sarajacobs.house.gov/imo/media/doc/safe_ai_act.pdf#page=84)

### [По проекту MONITOR Act для выпуска передовых моделей понадобятся независимая проверка и разрешение властей](https://www.govinfo.gov/content/pkg/BILLS-119s5856is/xhtml/BILLS-119s5856is.html)

### [Microsoft предлагает дать властям право задерживать выпуск опасных моделей](https://blogs.microsoft.com/blog/2026/12/08/ai-safety-cant-wait/)

По мнению [Microsoft](https://cdn-dynmedia-1.microsoft.com/is/content/microsoftcorp/microsoft/msc/documents/presentations/CSR/AI-Safety-Cant-Wait.pdf#page=33), после публикации весов доступ к модели должны контролировать операторы платформ и компании, которые её внедряют.

## Решения лабораторий

### [Anthropic отложила предобучение следующей модели минимум на шесть недель](https://darioamodei.com/post/we-must-pace-the-frontier-part-2)

### [OpenAI договорилась с четырьмя независимыми командами о проверке моделей](https://openai.com/index/our-first-phase-of-embedded-assessments/)

### [Шесть компаний договорились с Белым домом нанять внешних аудиторов до конца года](https://www.investing.com/news/stock-market-news/us-administration-officials-met-with-signers-ai-accord-on-thursday-5066029)

### [OpenAI и Anthropic ограничили доступ к результатам исследований в криптографии](https://openai.com/index/joint-statement-recent-advances-cryptography/)

### [Бывший министр армии США Дэн Дрисколл стал старшим советником OpenAI](https://openai.com/index/dan-driscoll-joins-openai/)

[Defense News US](https://defensenews.us/news/openai-mark-esper-military-ai) сообщило и о приглашении бывшего министра обороны Марка Эспера. Публичного подтверждения от OpenAI найти не удалось.

## Слушания в Конгрессе США

### [10 декабря в Палате представителей обсудили контроль над ИИ-агентами](https://docs.house.gov/Committee/Calendar/ByEvent.aspx?EventID=119635)

### [17 декабря в 17:00 мск Сенат обсудит экспортный контроль](https://www.banking.senate.gov/hearings/oversight-of-u-s-export-controls/)

В тот же день в **19:00 мск** пройдут [слушания о работе центра CAISSI](https://www.appropriations.senate.gov/hearings/a-review-of-the-center-for-advancing-innovation-and-standards-for-super-intelligence), который занимается стандартами ИИ. Голосований по законопроектам в повестках нет.
