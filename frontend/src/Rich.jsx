// Shows the model's Markdown nicely without a library: ``` code boxes, # headings,
// - / * bullets, **bold**. Kept tiny on purpose (the answers only use these).
function Bold({ text }) {
  return text.split("**").map((bit, j) => (j % 2 ? <b key={j}>{bit}</b> : bit));
}

function Lines({ text }) {
  const out = [];
  text.split("\n").forEach((line, i) => {
    const heading = line.match(/^\s*(#{1,4})\s+(.*)$/);
    const bullet = line.match(/^\s*[*-]\s+(.*)$/);
    if (heading) {
      const Tag = heading[1].length <= 2 ? "h3" : "h4";
      out.push(<Tag key={i} className="mdh"><Bold text={heading[2].replace(/\*\*/g, "")} /></Tag>);
    } else if (bullet) {
      out.push(<div key={i} className="mdli"><span aria-hidden="true">•</span><span><Bold text={bullet[1]} /></span></div>);
    } else if (line.trim() === "") {
      if (out.length && out[out.length - 1].type !== "br") out.push(<br key={i} />);
    } else {
      out.push(<div key={i}><Bold text={line} /></div>);
    }
  });
  return out;
}

export default function Rich({ text }) {
  return text.split("```").map((part, i) =>
    i % 2 === 1 ? (
      <pre key={i} className="code">{part.replace(/^\w*\n/, "")}</pre>
    ) : part.trim() ? (
      <div key={i} className="prose md"><Lines text={part.trim()} /></div>
    ) : null
  );
}
