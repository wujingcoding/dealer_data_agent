/** 端到端界面检查。由 Node 调用项目 .local 里的 Playwright Core，使用全新无头浏览器。 */
const {chromium} = require("../.local/frontend/node_modules/playwright-core");
const assert = require("node:assert/strict");

/** 验证各宽度首屏、键盘、聊天、图表、执行记录、重置与断网提示。 */
async function check(page, width) {
    await page.setViewportSize({width, height:850});
    await page.goto("http://127.0.0.1:8010/");
    await page.locator("#send:enabled").waitFor();
    await page.keyboard.press("Tab");
    assert.equal(await page.evaluate(() => document.activeElement.id), "send");
    await page.locator("nav button").nth(1).click();
    await page.locator("article canvas").waitFor();
    assert.equal(await page.locator("tbody tr").count(), 5);
    await page.locator("#sql summary").click();
    assert.match(await page.locator("#sql pre").textContent(), /SELECT/);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.locator("#reset").click();
    await page.locator("nav button").last().click();
    await page.locator("article details").first().waitFor();
    assert.match(await page.locator("article p").first().textContent(), /2 个网点/);
    await page.route("**/api/chat", route => route.fulfill({status:502,json:{detail:"模拟错误"}}));
    await page.locator("#question").fill("那法国呢？");
    await page.keyboard.press("Enter");
    await page.locator(".error").waitFor();
    await page.unroute("**/api/chat");
    console.log("PASS", width);
}

/** 全部检查结束后关闭本次创建的浏览器。 */
async function main() {
    const browser = await chromium.launch({channel:"chrome", headless:true});
    try {
        const page = await browser.newPage();
        page.setDefaultTimeout(8000);
        const errors = [];
        page.on("pageerror", error => errors.push(error.message));
        for (const width of [320,768,1024,1440]) await check(page, width);
        assert.deepEqual(errors, []);
    } finally {
        await browser.close();
    }
}
main();
