(function () {
  // hover tooltip for chart marks
  var tip = document.querySelector('.tip');
  document.addEventListener('mouseover', function (ev) {
    var t = ev.target.closest && ev.target.closest('[data-tip]');
    if (!t) { tip.hidden = true; return; }
    var r = t.getBoundingClientRect();
    tip.textContent = t.getAttribute('data-tip');
    tip.hidden = false;
    var half = tip.offsetWidth / 2 + 6;
    var x = Math.min(Math.max(r.left + r.width / 2, half), document.documentElement.clientWidth - half);
    tip.style.left = x + 'px';
    tip.style.top = (r.top - 8) + 'px';
  });
  function hideTip() { tip.hidden = true; }
  window.addEventListener('scroll', hideTip, { passive: true });
  window.addEventListener('resize', hideTip);
  document.addEventListener('mouseleave', hideTip);

  // table of contents: mark the section being read
  var links = [].slice.call(document.querySelectorAll('.toc a'));
  var heads = links.map(function (a) { return document.querySelector(a.getAttribute('href')); });
  function mark() {
    var cur = -1;
    heads.forEach(function (h, i) { if (h && h.getBoundingClientRect().top < 160) cur = i; });
    if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4) cur = links.length - 1;
    links.forEach(function (a, i) {
      a.classList.toggle('on', i === cur);
      a.classList.toggle('done', i < cur);
    });
  }
  if (links.length) { window.addEventListener('scroll', mark, { passive: true }); mark(); }

  // share: system share sheet where there is one, otherwise copy the link
  [].forEach.call(document.querySelectorAll('.share'), function (share) { share.addEventListener('click', function () {
    var url = location.href;
    if (navigator.share) { navigator.share({ title: document.title, url: url }).catch(function () {}); return; }
    if (navigator.clipboard) navigator.clipboard.writeText(url).then(function () {
      var label = share.lastChild; var old = label.textContent;
      label.textContent = 'Link copied'; setTimeout(function () { label.textContent = old; }, 1600);
    }, function () {});
  }); });
})();
