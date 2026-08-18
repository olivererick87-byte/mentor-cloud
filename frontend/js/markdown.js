/* Markdown mínimo e seguro (escape + subset). */
(function (global) {
  function escapeHtml(s) {
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function inline(s) {
    s = escapeHtml(s);
    s = s.replace(/`([^`]+)`/g, "<code>$1</code>");
    s = s.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
    s = s.replace(/(^|[\s(])\*([^*]+)\*/g, "$1<em>$2</em>");
    s = s.replace(/\[([^\]]+)\]\((https?:[^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
    return s;
  }

  function render(md) {
    const src = String(md || "").replace(/\r\n/g, "\n");
    const lines = src.split("\n");
    const out = [];
    let i = 0;
    let inCode = false;
    let code = [];
    let list = null;

    function closeList() {
      if (list) {
        out.push(list.type === "ol" ? "</ol>" : "</ul>");
        list = null;
      }
    }

    while (i < lines.length) {
      const line = lines[i];

      if (line.startsWith("```")) {
        if (inCode) {
          out.push("<pre><code>" + escapeHtml(code.join("\n")) + "</code></pre>");
          code = [];
          inCode = false;
        } else {
          closeList();
          inCode = true;
        }
        i += 1;
        continue;
      }
      if (inCode) {
        code.push(line);
        i += 1;
        continue;
      }

      if (/^\s*\|.+\|\s*$/.test(line) && i + 1 < lines.length && /^\s*\|?\s*[-:| ]+\|\s*$/.test(lines[i + 1])) {
        closeList();
        const rows = [];
        while (i < lines.length && /^\s*\|/.test(lines[i])) {
          const cells = lines[i].trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());
          rows.push(cells);
          i += 1;
          if (rows.length === 1 && i < lines.length && /^\s*\|?\s*[-:| ]+\|/.test(lines[i])) {
            i += 1;
          }
        }
        if (rows.length) {
          const head = rows[0];
          const body = rows.slice(1);
          let t = "<table><thead><tr>" + head.map((c) => "<th>" + inline(c) + "</th>").join("") + "</tr></thead><tbody>";
          body.forEach((r) => {
            t += "<tr>" + r.map((c) => "<td>" + inline(c) + "</td>").join("") + "</tr>";
          });
          t += "</tbody></table>";
          out.push(t);
        }
        continue;
      }

      if (/^---+$/.test(line.trim())) {
        closeList();
        out.push("<hr>");
        i += 1;
        continue;
      }
      if (!line.trim()) {
        closeList();
        i += 1;
        continue;
      }
      const hm = /^(#{1,3})\s+(.*)$/.exec(line);
      if (hm) {
        closeList();
        const lvl = hm[1].length;
        out.push("<h" + lvl + ">" + inline(hm[2]) + "</h" + lvl + ">");
        i += 1;
        continue;
      }
      if (/^> /.test(line)) {
        closeList();
        out.push("<blockquote>" + inline(line.replace(/^>\s?/, "")) + "</blockquote>");
        i += 1;
        continue;
      }
      const ul = /^[-*]\s+(.*)$/.exec(line);
      if (ul) {
        if (!list || list.type !== "ul") {
          closeList();
          list = { type: "ul" };
          out.push("<ul>");
        }
        out.push("<li>" + inline(ul[1]) + "</li>");
        i += 1;
        continue;
      }
      const ol = /^\d+\.\s+(.*)$/.exec(line);
      if (ol) {
        if (!list || list.type !== "ol") {
          closeList();
          list = { type: "ol" };
          out.push("<ol>");
        }
        out.push("<li>" + inline(ol[1]) + "</li>");
        i += 1;
        continue;
      }
      closeList();
      out.push("<p>" + inline(line) + "</p>");
      i += 1;
    }
    if (inCode) out.push("<pre><code>" + escapeHtml(code.join("\n")) + "</code></pre>");
    closeList();
    return out.join("\n");
  }

  global.MentorMD = { render };
})(window);
