const { chromium } = require('playwright-core');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { pathToFileURL } = require('node:url');
const assert = require('node:assert/strict');

async function print(player, temp, out) {
  const browser = await chromium.launch({ channel: 'chrome' });
  try {
    const page = await browser.newPage({
      offline: true,
      viewport: { width: 688, height: 1030 },
    });
    const faces = [400, 700].map((w) => {
      const data = readFileSync(join(temp, w + '.ttf')).toString('base64');
      return (
        '@font-face{font-family:"Noto Sans SC";font-weight:' +
        w +
        ';src:url(data:font/ttf;base64,' +
        data +
        ') format("truetype")}'
      );
    });
    await page.emulateMedia({ media: 'print' });
    for (const [name, file] of [
      ['guide', player],
      ['tabletop', join(temp, 'tabletop.html')],
    ]) {
      await page.goto(pathToFileURL(file).href);
      await page.addStyleTag({ content: faces.join('') });
      await page.evaluate(async () => {
        for (const w of [400, 700]) {
          const loaded = await document.fonts.load(w + ' 16px "Noto Sans SC"');
          if (loaded.length !== 1) throw Error('Missing print font');
        }
        await document.fonts.ready;
      });
      const issues = await page.evaluate((guide) => {
        const errors = [];
        for (const el of document.querySelectorAll(
          guide ? '.paper' : 'section',
        )) {
          const limit = ((guide ? 273 : 277) * 96) / 25.4;
          if (el.getBoundingClientRect().height > limit)
            errors.push('Page too tall: ' + el.innerText.slice(0, 32));
        }
        for (const el of document.querySelectorAll('th,td,.note,article')) {
          if (
            el.scrollHeight > el.clientHeight + 1 ||
            el.scrollWidth > el.clientWidth + 1
          )
            errors.push('Overflow: ' + el.innerText.slice(0, 32));
        }
        for (const el of document.querySelectorAll('.sheet article')) {
          const bounds = el.getBoundingClientRect();
          for (const item of el.children) {
            const rect = item.getBoundingClientRect();
            if (
              rect.bottom > bounds.bottom - 6 ||
              (rect.top < bounds.top + 6 && rect.height)
            )
              errors.push('Inside cut margin: ' + el.innerText.slice(0, 32));
          }
        }
        return errors;
      }, name === 'guide');
      assert.deepEqual(issues, []);
      await page.pdf({
        path: join(out, name + '.pdf'),
        preferCSSPageSize: true,
        printBackground: true,
        tagged: true,
        outline: name === 'guide',
      });
      console.log(name + ' laid out without overflow');
    }
  } finally {
    await browser.close();
  }
}
print(...process.argv.slice(2)).catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
