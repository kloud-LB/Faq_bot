<template>
  <div class="rich-editor">
    <div ref="editorEl" class="editor-container"></div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch, onBeforeUnmount } from "vue";
import Quill from "quill";
import "quill/dist/quill.snow.css";

const props = defineProps({
  modelValue: { type: String, default: "" },
});

const emit = defineEmits(["update:modelValue"]);

const editorEl = ref(null);
let quill = null;

onMounted(() => {
  quill = new Quill(editorEl.value, {
    theme: "snow",
    modules: {
      toolbar: [
        ["bold", "italic", "underline"],
        [{ list: "ordered" }, { list: "bullet" }],
        ["link", "image"],
        ["clean"],
      ],
    },
    placeholder: "请输入答案内容...",
  });

  if (props.modelValue) {
    quill.root.innerHTML = props.modelValue;
  }

  quill.on("text-change", () => {
    const html = quill.root.innerHTML;
    emit("update:modelValue", html === "<p><br></p>" ? "" : html);
  });
});

watch(
  () => props.modelValue,
  (val) => {
    if (quill && val !== quill.root.innerHTML) {
      quill.root.innerHTML = val || "";
    }
  }
);

onBeforeUnmount(() => {
  quill = null;
});
</script>

<style scoped>
.editor-container {
  min-height: 200px;
}
.editor-container :deep(.ql-editor) {
  min-height: 200px;
  font-size: 14px;
}
</style>
