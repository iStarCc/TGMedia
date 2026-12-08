<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from "vue";
import { useApiError } from "@/composables/useApiError";
import MIcon from "@/components/common/MIcon.vue";
import { apiFetch } from "@/utils/api";
import { onAuthResult, pickSharedFolder } from "@/utils/fnos";

interface SharedFolder {
  path: string;
  display: string;
}

const props = defineProps<{
  placeholder?: string;
  compact?: boolean;
}>();

const model = defineModel<string>({ required: true });

const { withErrorHandling } = useApiError();
const available = ref(false);
const folders = ref<SharedFolder[]>([]);
const authorizing = ref(false);

async function fetchFolders() {
  const res = await apiFetch("/api/fs/shared-folders");
  if (!res.ok) return;
  const data: { available: boolean; folders: SharedFolder[] } = await res.json();
  available.value = data.available;
  folders.value = data.folders;
}

async function refreshAfterAuthorize() {
  const known = new Set(folders.value.map((f) => f.path));
  await fetchFolders();
  const added = folders.value.filter((f) => !known.has(f.path));
  if (added.length === 1) model.value = added[0].path;
}

async function authorize() {
  authorizing.value = true;
  await withErrorHandling(async () => {
    if (await pickSharedFolder()) await refreshAfterAuthorize();
  }, { fallback: "目录授权失败" });
  authorizing.value = false;
}

let stopListening: (() => void) | null = null;

onMounted(async () => {
  await fetchFolders();
  if (available.value) stopListening = onAuthResult(refreshAfterAuthorize);
});
onBeforeUnmount(() => stopListening?.());
</script>

<template>
  <div class="space-y-1.5">
    <div class="flex gap-2">
      <input
        v-model="model"
        type="text"
        :placeholder="props.placeholder"
        class="min-w-0 flex-1 rounded-lg border border-surface-border bg-surface outline-none focus:border-primary font-mono"
        :class="props.compact ? 'px-3 py-1.5 text-xs' : 'px-3 py-2 text-sm'"
      />
      <button
        v-if="available"
        class="flex shrink-0 items-center gap-1 rounded-lg border border-surface-border px-3 text-xs cursor-pointer transition-colors hover:bg-surface disabled:opacity-50"
        :disabled="authorizing"
        @click="authorize"
      >
        <MIcon name="folder_open" :size="16" />
        授权目录
      </button>
    </div>
    <div v-if="folders.length" class="flex flex-wrap gap-1.5">
      <button
        v-for="folder in folders"
        :key="folder.path"
        class="max-w-full truncate rounded-md px-2 py-0.5 text-xs cursor-pointer transition-colors"
        :class="model === folder.path ? 'bg-primary/10 text-primary' : 'bg-surface text-text-muted hover:text-text-primary'"
        :title="folder.path"
        @click="model = folder.path"
      >
        {{ folder.display }}
      </button>
    </div>
  </div>
</template>
