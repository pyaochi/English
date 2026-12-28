(() => {
  const editor = document.querySelector("#body");
  const insert = document.querySelector("#insert");
  const update = () => {
    const count = (editor.value.match(/[\p{L}\p{N}]+(?:[’'-][\p{L}\p{N}]+)*/gu) || []).length;
    document.querySelector("#counter").textContent = `${count} word${count === 1 ? "" : "s"}`;
    insert.hidden = Boolean(editor.value.trim());
  };
  insert.onclick = () => {
    if (editor.value.trim()) return;
    editor.value = document.querySelector("#outline").textContent;
    update();
    editor.focus();
  };
  editor.addEventListener("input", update);
  update();
})();
