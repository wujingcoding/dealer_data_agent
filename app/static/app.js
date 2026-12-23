/* 浏览器交互入口。依赖 index.html、本地 ECharts 与 FastAPI，使用 textContent 输出模型内容。 */
const $ = selector => document.querySelector(selector);
const charts = [];
let sessionId = null;
const routes = {parameter_query:"参数查询", text_to_sql:"受限 SQL 分析", knowledge:"知识检索",
    hybrid:"混合问答", clarification:"补充条件", unsupported:"超出范围", uncovered:"数据未覆盖"};

/** 按文本安全地创建 DOM 节点。 */
function append(parent, tag, text = "", css = "") {
    const el = document.createElement(tag);
    el.textContent = text;
    el.className = css;
    parent.append(el);
    return el;
}

/** 等待时禁止重复提交，完成后让键盘用户继续提问。 */
function busy(value) {
    document.querySelectorAll("button,input").forEach(el => { el.disabled = value; });
    $("#send").textContent = value ? "查询中…" : "发送 ↑";
    if (!value) $("#question").focus({preventScroll:true});
}

/** 把最新答复带入视野，窄屏使用文档滚动。 */
function scrollChat() {
    $("#scroll").scrollTop = $("#scroll").scrollHeight;
    if (matchMedia("(max-width:820px)").matches) $("footer").scrollIntoView({block:"end"});
}

/** 仅把有类别与数值的短表转成柱状图，同时保留无障碍数据表。 */
function drawChart(parent, table) {
    if (!window.echarts || !table.rows.length || table.rows.length > 12 || table.columns.length < 2) return;
    if (table.rows.some(row => row.slice(1).some(cell => typeof cell !== "number"))) return;
    const div = append(parent, "div", "", "chart");
    div.setAttribute("aria-hidden", "true");
    const chart = echarts.init(div);
    const labels = table.rows.map(row => row[0]);
    const series = table.columns.slice(1).map((name, index) => ({
        name, type:"bar", barMaxWidth:40, data:table.rows.map(row => row[index+1])
    }));
    chart.setOption({
        animation:false, color:["#106859","#bd681d","#496d95"],
        tooltip:{trigger:"axis",renderMode:"richText"}, legend:{bottom:0},
        grid:{top:24,left:44,right:16,bottom:72}, series,
        xAxis:{type:"category",data:labels,axisLabel:{rotate:labels.length>5?25:0}},
        yAxis:{type:"value",minInterval:1}
    });
    charts.push(chart);
}

/** 表头来自工具，表格内容不参与 HTML 拼接。 */
function drawTable(parent, data) {
    const box = append(parent, "div", "", "table");
    box.tabIndex = 0;
    const table = append(box, "table");
    const header = append(append(table, "thead"), "tr");
    for (const col of data.columns) append(header, "th", col).scope = "col";
    const body = append(table, "tbody");
    for (const row of data.rows) {
        const tr = append(body, "tr");
        for (const value of row) append(tr, "td", value);
    }
    drawChart(parent, data);
}

/** 只显示后端实际返回的步骤、SQL 及查询条件。 */
function trace(data) {
    $("#route").textContent = routes[data.route] || "发送问题后查看本轮步骤";
    $("#cost").textContent = data.route ? data.elapsed_ms + " ms" : "";
    $("#steps").replaceChildren();
    for (const step of data.steps || []) append($("#steps"), "li", step);
    $("#params").hidden = !data.plan;
    $("#params pre").textContent = JSON.stringify(data.plan || {}, null, 2);
    $("#sql").hidden = !data.sql;
    $("#sql pre").textContent = data.sql || "";
}

/** 组合答案、统计说明与原文引用。 */
function render(data) {
    const article = append($("#messages"), "article");
    append(article, "small", routes[data.route] || "答复");
    append(article, "p", data.answer);
    if (data.table) drawTable(article, data.table);
    if (data.method) append(article, "p", data.method, "muted");
    for (const ref of data.sources) {
        const details = append(article, "details");
        append(details, "summary", ref.section + " · " + ref.source);
        append(details, "p", ref.text);
        append(details, "small", ref.chunk_id + " · 相似度 " + ref.score);
    }
    trace(data);
}

/** POST 本轮消息及上次收到的会话 ID。 */
async function ask(message) {
    if (!message || $("#send").disabled) return;
    busy(true);
    $("#intro").hidden = true;
    $("#question").value = "";
    append($("#messages"), "p", message, "user");
    const progress = append($("#messages"), "p", "正在查询…", "muted");
    scrollChat();
    try {
        const response = await fetch("/api/chat", {
            method:"POST", headers:{"Content-Type":"application/json"},
            body:JSON.stringify({message, session_id:sessionId})
        });
        const data = await response.json();
        if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "请求格式不正确");
        sessionId = data.session_id;
        render(data);
    } catch (error) {
        trace({});
        append($("#messages"), "p", "查询失败，请重试。 " + error.message, "error");
    } finally {
        progress.remove();
        busy(false);
        scrollChat();
    }
}

/** 清空浏览器状态，下一次请求由后端分配新 ID。 */
function reset() {
    sessionId = null;
    charts.splice(0).forEach(chart => chart.dispose());
    $("#messages").replaceChildren();
    $("#question").value = "";
    $("#intro").hidden = false;
    trace({});
    $("#question").focus({preventScroll:true});
}

/** 读取真实运行配置，JSON 模式提供可用的分组示例。 */
async function init() {
    busy(true);
    try {
        const response = await fetch("/api/status");
        if (!response.ok) throw new Error();
        const data = await response.json();
        $("#status").textContent = data.model + "  ·  " + data.source.toUpperCase();
        $("#meta").textContent = "合成教学数据　·　" + data.version + "　·　快照 " + data.as_of;
        $("#panel").hidden = !data.learning;
        const env = {"数据源":data.source,"规划器":data.model,"向量":data.embedding,"版本":data.version};
        for (const [key,value] of Object.entries(env)) {
            append($("#runtime"), "dt", key);
            append($("#runtime"), "dd", value);
        }
        if (data.source === "json") {
            $("#ranking").textContent = "按城市统计德国网点数量";
            $("#ranking").previousElementSibling.textContent = "02　城市分布";
        }
        busy(false);
    } catch {
        $("#meta").textContent = $("#status").textContent = "服务连接失败，请检查后端并刷新";
    }
}

$("form").addEventListener("submit", event => {event.preventDefault(); ask($("#question").value.trim());});
$("#reset").addEventListener("click", reset);
document.querySelectorAll("nav button").forEach(button => {
    button.addEventListener("click", () => ask(button.lastChild.textContent));
});
document.querySelectorAll(".shortcuts button").forEach(b => b.addEventListener("click", () => ask(b.textContent)));
window.addEventListener("resize", () => charts.forEach(chart => chart.resize()));
init();
