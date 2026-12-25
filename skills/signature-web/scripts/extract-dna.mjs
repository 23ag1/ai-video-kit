#!/usr/bin/env node
/**
 * Снимает измеримую «ДНК» чужого сайта: какие размеры шрифта, интерлиньяжи,
 * трекинги, отступы, цвета, радиусы, тени и длительности переходов реально
 * используются — с частотой каждого значения.
 *
 * Смысл: насмотренность должна собираться из чисел, а не из впечатлений.
 * Копировать чужой сайт не нужно — нужно видеть, какие решения принимают те,
 * кто делает хорошо, и насколько узкий у них набор.
 *
 * Запуск:
 *   node extract-dna.mjs --url https://example.com --slug example
 *
 * Пишет: library/<slug>.md (сводка для чтения) и library/<slug>.json (сырое).
 */

import { chromium } from 'playwright';
import { mkdirSync, writeFileSync } from 'node:fs';
import { resolve, join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));

function parseArgs(argv) {
  const args = {};
  for (let i = 2; i < argv.length; i += 2) args[argv[i].replace(/^--/, '')] = argv[i + 1];
  return args;
}

const COLLECT = () => {
  const tally = (map, key) => {
    if (!key || key === 'none' || key === 'normal' || key === '0px' || key === 'auto') return;
    map[key] = (map[key] || 0) + 1;
  };

  const data = {
    fontSize: {}, lineHeight: {}, letterSpacing: {}, fontFamily: {}, fontWeight: {},
    spacing: {}, radius: {}, shadow: {}, transition: {}, easing: {},
    colorText: {}, colorBg: {}, animation: {},
  };

  const elements = Array.from(document.querySelectorAll('body *')).slice(0, 4000);
  for (const el of elements) {
    const s = getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) continue;

    const hasText = Array.from(el.childNodes).some(
      (n) => n.nodeType === 3 && n.textContent.trim()
    );
    if (hasText) {
      tally(data.fontSize, s.fontSize);
      tally(data.lineHeight, s.lineHeight);
      tally(data.letterSpacing, s.letterSpacing);
      tally(data.fontFamily, s.fontFamily.split(',')[0].replace(/["']/g, '').trim());
      tally(data.fontWeight, s.fontWeight);
      tally(data.colorText, s.color);
    }
    if (s.backgroundColor && s.backgroundColor !== 'rgba(0, 0, 0, 0)') {
      tally(data.colorBg, s.backgroundColor);
    }
    for (const prop of ['paddingTop', 'paddingBottom', 'marginTop', 'marginBottom', 'gap', 'rowGap']) {
      tally(data.spacing, s[prop]);
    }
    tally(data.radius, s.borderRadius);
    tally(data.shadow, s.boxShadow);
    tally(data.transition, s.transitionDuration);
    tally(data.easing, s.transitionTimingFunction);
    tally(data.animation, s.animationName);
  }

  // Ритм секций: высоты прямых детей main или body.
  const root = document.querySelector('main') || document.body;
  const sections = Array.from(root.children)
    .map((el) => Math.round(el.getBoundingClientRect().height))
    .filter((h) => h > 40);

  const container = (() => {
    const candidates = Array.from(document.querySelectorAll('main > *, body > div > *'))
      .map((el) => Math.round(el.getBoundingClientRect().width))
      .filter((w) => w > 200);
    candidates.sort((a, b) => b - a);
    return candidates.slice(0, 8);
  })();

  // Сайт может быть целиком на canvas: тогда его ДНК не в CSS, и это надо
  // сказать прямо, а не отдавать пустую сводку.
  const canvases = Array.from(document.querySelectorAll('canvas')).map((c) => {
    const r = c.getBoundingClientRect();
    return { w: Math.round(r.width), h: Math.round(r.height) };
  });
  const textNodes = Array.from(document.querySelectorAll('body *')).filter((el) =>
    Array.from(el.childNodes).some((n) => n.nodeType === 3 && n.textContent.trim())
  ).length;

  return {
    data,
    canvases,
    textNodes,
    sections,
    container,
    viewport: { width: window.innerWidth, height: window.innerHeight },
    docHeight: document.documentElement.scrollHeight,
    fontsLoaded: Array.from(document.fonts || []).map((f) => `${f.family} ${f.weight}`).slice(0, 12),
  };
};

/** Топ значений по частоте — именно узость набора отличает системную работу. */
function top(map, n = 10) {
  return Object.entries(map)
    .sort((a, b) => b[1] - a[1])
    .slice(0, n)
    .map(([value, count]) => `${value} (${count})`);
}

function toMarkdown(url, slug, result, weights) {
  const d = result.data;
  const uniq = (m) => Object.keys(m).length;
  return `# ДНК: ${slug}

Источник: ${url}
Снято: ${new Date().toISOString().slice(0, 10)}, окно ${result.viewport.width}×${result.viewport.height}, высота документа ${result.docHeight}px

## Типографика

- Шрифты: ${top(d.fontFamily, 4).join(', ') || '—'}
- Размеров в ходу: **${uniq(d.fontSize)}** → ${top(d.fontSize, 10).join(', ')}
- Начертания: ${top(d.fontWeight, 6).join(', ')}
- Интерлиньяжи: ${top(d.lineHeight, 6).join(', ')}
- Трекинги: ${top(d.letterSpacing, 6).join(', ') || 'не задан нигде'}
- Загруженные начертания: ${result.fontsLoaded.join(' · ') || '—'}

## Пространство

- Значений отступов в ходу: **${uniq(d.spacing)}** → ${top(d.spacing, 12).join(', ')}
- Ширины контейнеров: ${result.container.slice(0, 5).join(', ')}
- Высоты секций: ${result.sections.slice(0, 12).join(', ')}

## Цвет

- Цветов текста: **${uniq(d.colorText)}** → ${top(d.colorText, 6).join(', ')}
- Цветов фона: **${uniq(d.colorBg)}** → ${top(d.colorBg, 6).join(', ')}

## Форма и глубина

- Радиусы: ${top(d.radius, 6).join(', ') || '—'}
- Тени: ${top(d.shadow, 4).join(', ') || 'нет теней'}

## Движение

- Длительности переходов: ${top(d.transition, 6).join(', ') || 'нет переходов'}
- Кривые: ${top(d.easing, 4).join(', ') || '—'}
- Именованные анимации: ${top(d.animation, 6).join(', ') || '—'}

## Вес

- JS ${weights.js} КБ · CSS ${weights.css} КБ · картинки ${weights.image} КБ · шрифты ${weights.font} КБ · всего ${weights.total} КБ

## Природа сайта

- Текстовых узлов в DOM: **${result.textNodes}**
- Canvas: ${result.canvases.length ? result.canvases.map((c) => `${c.w}×${c.h}`).join(', ') : 'нет'}
${result.textNodes < 20 && result.canvases.length ? '- **Сайт построен на canvas: типографика и раскладка живут в GPU-сцене, а не в CSS. Разбирать его надо через site-teardown и покадрово, а не по вычисленным стилям.**' : ''}

## Что из этого следует

_Заполнить вручную после просмотра скриншотов: какой приём здесь главный,
за счёт чего держится ощущение качества, что из этого переносимо._
`;
}

async function main() {
  const args = parseArgs(process.argv);
  if (!args.url) throw new Error('Укажите --url');
  const slug = args.slug || new URL(args.url).hostname.replace(/^www\./, '').replace(/\./g, '-');
  const libDir = resolve(args.out || join(HERE, '..', 'library'));
  mkdirSync(libDir, { recursive: true });

  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    // Сайты с непрерывной сетевой активностью (аналитика, стримы) никогда не
    // доходят до networkidle — для них хватает load плюс выдержка.
    try {
      await page.goto(args.url, { waitUntil: 'networkidle', timeout: 45_000 });
    } catch {
      await page.goto(args.url, { waitUntil: 'load', timeout: 60_000 });
      await page.waitForTimeout(4000);
    }
    // Прелоадер, ленивая подгрузка и появление по скроллу: без прохода по
    // странице снимается пустая заготовка.
    await page.waitForTimeout(3000);
    await page.evaluate(async () => {
      const height = document.documentElement.scrollHeight;
      for (let y = 0; y < height; y += window.innerHeight * 0.8) {
        window.scrollTo(0, y);
        await new Promise((r) => setTimeout(r, 250));
      }
      window.scrollTo(0, 0);
      await new Promise((r) => setTimeout(r, 500));
    });

    const result = await page.evaluate(COLLECT);
    const weights = await page.evaluate(() => {
      const acc = { js: 0, css: 0, image: 0, font: 0, total: 0 };
      for (const e of performance.getEntriesByType('resource')) {
        const kb = (e.transferSize || e.encodedBodySize || 0) / 1024;
        acc.total += kb;
        if (e.initiatorType === 'script') acc.js += kb;
        else if (e.initiatorType === 'link' || e.initiatorType === 'css') acc.css += kb;
        else if (e.initiatorType === 'img') acc.image += kb;
        else if (/\.(woff2?|ttf|otf)/.test(e.name)) acc.font += kb;
      }
      return Object.fromEntries(Object.entries(acc).map(([k, v]) => [k, Math.round(v)]));
    });

    await page.screenshot({ path: join(libDir, `${slug}-full.png`), fullPage: true });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(600);
    await page.screenshot({ path: join(libDir, `${slug}-mobile.png`), fullPage: true });

    writeFileSync(join(libDir, `${slug}.json`), JSON.stringify({ url: args.url, ...result, weights }, null, 2));
    writeFileSync(join(libDir, `${slug}.md`), toMarkdown(args.url, slug, result, weights));

    console.log(`Готово: ${join(libDir, `${slug}.md`)}`);
    console.log(`Скриншоты: ${slug}-full.png, ${slug}-mobile.png`);
    console.log(`Размеров шрифта: ${Object.keys(result.data.fontSize).length}, отступов: ${Object.keys(result.data.spacing).length}, вес: ${weights.total} КБ`);
  } finally {
    await browser.close();
  }
}

main().catch((error) => {
  // Тяжёлые WebGL-сайты не доходят до готовности за отведённое время. Молчать
  // об этом нельзя: в библиотеке останется дыра, о которой никто не вспомнит.
  const args = parseArgs(process.argv);
  const slug = args.slug || 'unknown';
  const libDir = resolve(args.out || join(HERE, '..', 'library'));
  try {
    mkdirSync(libDir, { recursive: true });
    writeFileSync(
      join(libDir, `${slug}.md`),
      `# ДНК: ${slug}\n\nИсточник: ${args.url}\nСнято: ${new Date().toISOString().slice(0, 10)}\n\n` +
        `## Снять не удалось\n\nПричина: ${error.message.split('\n')[0]}\n\n` +
        `Обычно это значит, что сайт построен на canvas и грузится дольше отведённого\n` +
        `времени. Вычисленные стили для такой работы всё равно пусты — разбирать её\n` +
        `надо через /site-teardown и покадрово, а не этим скриптом.\n`
    );
    console.error(`Не удалось снять ДНК (${error.message.split('\n')[0]}). Карточка с пометкой записана.`);
  } catch {
    console.error(`Не удалось снять ДНК: ${error.message}`);
  }
  process.exit(2);
});
