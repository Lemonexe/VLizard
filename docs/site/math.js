// CDN scripts execute in document order because both use defer.
for (const element of document.querySelectorAll('.math')) {
  katex.render(element.textContent, element, {
    displayMode: element.dataset.display === 'true',
    throwOnError: false,
  });
}
