<script setup lang="ts">
import { ElMessage } from 'element-plus'
import type { UploadFile } from 'element-plus'

const emit = defineEmits<{ pick: [file: File] }>()

const ALLOWED = ['.txt', '.md', '.markdown', '.pdf', '.doc', '.docx']
const MAX_SIZE = 10 * 1024 * 1024

function onChange(uploadFile: UploadFile) {
  const file = uploadFile.raw
  if (!file) return
  const suffix = file.name.slice(file.name.lastIndexOf('.')).toLowerCase()
  if (!ALLOWED.includes(suffix)) {
    ElMessage.error('不支持的文件类型，仅支持 txt、md、markdown、pdf、doc、docx')
    return
  }
  if (file.size > MAX_SIZE) {
    ElMessage.error('文件大小超过限制（10MB）')
    return
  }
  emit('pick', file)
}
</script>

<template>
  <el-upload
    drag
    accept=".txt,.md,.markdown,.pdf,.doc,.docx"
    :auto-upload="false"
    :show-file-list="false"
    :on-change="onChange"
  >
    <div class="p-4">将文件拖到此处，或<em>点击上传</em></div>
    <template #tip>
      <div class="text-sm text-gray-500">
        支持 txt / md / markdown / pdf / doc / docx，大小不超过 10MB
      </div>
    </template>
  </el-upload>
</template>
