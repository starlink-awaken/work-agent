// 浏览器面每日自检：真实页面加载 + 结构化抓取，验证 Chromium 长期稳定
// budget-seconds: 60  (page.goto timeout 45s + 余量；worker 的 payload timeout 必须 ≥ 它)
const { chromium } = require("playwright");
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage();
  const t0 = Date.now();
  await p.goto("https://quotes.toscrape.com/", { waitUntil: "domcontentloaded", timeout: 45000 });
  const quotes = await p.$$eval(".quote", qs => qs.map(q => ({
    text: q.querySelector(".text")?.textContent,
    author: q.querySelector(".author")?.textContent
  })));
  const title = await p.title();
  await b.close();
  console.log(JSON.stringify({
    source: "quotes.toscrape.com", page_title: title,
    quote_count: quotes.length, ms: Date.now() - t0,
    first_author: quotes[0]?.author, scraped_at: new Date().toISOString()
  }));
})().catch(e => { console.error(e.message.slice(0, 200)); process.exit(1); });
