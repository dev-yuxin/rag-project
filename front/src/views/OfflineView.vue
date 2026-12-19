<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { onMounted, ref } from 'vue'
import { getAllTasks } from '../api/offline'
import ImportedList from '../components/ImportedList.vue'
import ImportingList from '../components/ImportingList.vue'
import UploadZone from '../components/UploadZone.vue'
import type { ImportingItem, Task } from '../types'

const importingItems = ref<ImportingItem[]>([])
const importedTasks = ref<Task[]>([])
const loading = ref(false)

async function loadImported() {
  loading.value = true
  try {
    const { task_list } = await getAllTasks()
    // 离线页只展示有文件名的 offline 任务
    importedTasks.value = (task_list ?? []).filter((t) => t.filename)
  } catch {
    // 拦截器已提示错误
  } finally {
    loading.value = false
  }
}

function addFile(file: File) {
  if (importingItems.value.some((i) => i.filename === file.name)) {
    ElMessage.warning('该文件已在待导入列表中')
    return
  }
  importingItems.value.push({
    file,
    filename: file.name,
    state: 'pending',
    task: null,
    error: '',
  })
}

function onBuilt(item: ImportingItem) {
  importingItems.value = importingItems.value.filter((i) => i !== item)
  // 后端先置终态再落库，稍延迟刷新，避免刷新时任务尚未写入
  setTimeout(loadImported, 500)
}

onMounted(loadImported)
</script>

<template>
  <div class="mx-auto flex max-w-4xl flex-col gap-4 p-6">
    <UploadZone @pick="addFile" />
    <div>
      <el-button :loading="loading" @click="loadImported">刷新</el-button>
    </div>
    <h2 class="text-lg font-bold">正在导入</h2>
    <ImportingList
      :items="importingItems"
      @built="onBuilt"
      @remove="importingItems = importingItems.filter((i) => i !== $event)"
    />
    <h2 class="text-lg font-bold">已导入</h2>
    <ImportedList :tasks="importedTasks" @refresh="loadImported" />
  </div>
</template>
