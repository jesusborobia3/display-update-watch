// Buscador por modelo o marca sobre data/models.json (se carga al abrir search.html).
(function () {
  var q = document.getElementById("q"), out = document.getElementById("r"), n = document.getElementById("n");
  var size = document.getElementById("size");
  var rows = null, MAX = 200, MIN = { 3: 8, 4: 7 };
  function norm(s) { return (s || "").toLowerCase().replace(/[^a-z0-9]/g, ""); }
  function cell(v, i) {
    var td = document.createElement("td");
    if (v === null || v === undefined) { td.textContent = i in MIN ? "not declared" : "–"; if (i in MIN) td.className = "miss"; return td; }
    td.textContent = String(v);
    if (i in MIN && v < MIN[i]) td.className = "below";
    return td;
  }
  function run() {
    if (!rows) return;
    var t = norm(q.value);
    var hasSize = size && (size.value !== "" || size.validity.badInput);
    var inches = hasSize ? size.valueAsNumber : NaN;
    out.textContent = "";
    if (t.length < 2 && !hasSize) { n.textContent = rows.length + " models loaded"; return; }
    var hits = 0;
    for (var k = 0; k < rows.length && hits < MAX; k++) {
      var r = rows[k];
      if (r.key.indexOf(t) === -1) continue;
      var diagonal = r.v[9];
      if (hasSize && (diagonal == null || Number(diagonal) !== inches)) continue;
      hits++;
      var tr = document.createElement("tr");
      var a = document.createElement("a");
      a.href = "brand/" + r.v[8] + ".html"; a.textContent = r.v[0] || "(no name)";
      var td = document.createElement("td"); td.appendChild(a); tr.appendChild(td);
      var m = document.createElement("td");
      if (r.v[7]) {
        var l = document.createElement("a");
        l.href = "https://eprel.ec.europa.eu/screen/product/electronicdisplays/" + encodeURIComponent(r.v[7]);
        l.rel = "nofollow noopener"; l.textContent = r.v[1] || "(no model id)"; m.appendChild(l);
      } else { m.textContent = r.v[1] || ""; }
      tr.appendChild(m);
      var kind = document.createElement("td"); kind.textContent = r.v[2]; tr.appendChild(kind);
      if (size) tr.appendChild(cell(diagonal, 9));
      for (var i = 3; i <= 6; i++) tr.appendChild(cell(r.v[i], i));
      out.appendChild(tr);
    }
    n.textContent = hits >= MAX ? "first " + MAX + " results" : hits + " results";
  }
  n.textContent = "loading…";
  fetch("data/models.json").then(function (r) { return r.json(); }).then(function (d) {
    rows = d.rows.map(function (v) { return { v: v, key: norm(v[0]) + " " + norm(v[1]) }; });
    run();
  }).catch(function () { n.textContent = "could not load data/models.json"; });
  q.addEventListener("input", run);
  if (size) size.addEventListener("input", run);
})();
