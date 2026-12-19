<script setup lang="ts">
import { ElMessageBox } from 'element-plus'
import { onUnmounted } from 'vue'
import { getTask, hasFile, uploadFile } from '../api/offline'
import { importStateTagType, importStateText } from '../labels'
import type { ImportingItem } from '../types'
import StepsCell from './StepsCell.vue'
import { poll, type Poller } from '../utils/poller'

defineProps<{ items: ImportingItem[] }>()
const emit = defineEmits<{ built: [item: ImportingItem]; remove: [item: ImportingItem] }>()

const pollers = new Map<ImportingItem, Poller>()
onUnmounted(() => pollers.forEach((p) => p.stop()))

async function startBuild(item: ImportingItem) {
  if (item.state === 'building') return
  const prev = item.state
  // 前置检查期间即置 building，禁用按钮，防止重复点击发起重复上传
  item.state = 'building'
  try {
    const { is_running, is_existed } = await hasFile(item.filename)
    if (is_running) {
      item.state = prev
      await ElMessageBox.alert('文件正在处理中，请稍后再试', '提示', { type: 'warning' })
      return
    }
    if (is_existed) {
      await ElMessageBox.confirm('文件已存在，确定执行覆盖操作吗', '提示', {
        type: 'warning',
      })
    }
    const { task_id } = await uploadFile(item.file)
    if (!task_id) {
      item.state = prev
      return
    }
    item.error = ''
    item.task = null
    const poller = poll(async () => {
      try {
        const { task } = await getTask(task_id)
        if (!task) {
          item.state = 'failed'
          return false
        }
        item.task = task
        if (task.status === 1 || task.status === 2) {
          emit('built', item)
          return false
        }
        if (task.status === -1) {
          item.state = 'failed'
          return false
        }
        return true
      } catch (error) {
        item.state = 'failed'
        item.error = (error as Error).message
        return false
      }
    })
    pollers.set(item, poller)
    poller.finished.then((result) => {
      pollers.delete(item)
      if (result === 'timeout') item.state = 'timeout'
    })
  } catch (error) {
    // 取消弹窗（'cancel'/'close'）不视为错误，恢复原状态；接口错误拦截器已提示
    if (error !== 'cancel' && error !== 'close') {
      item.state = 'failed'
      item.error = (error as Error).message
    } else {
      item.state = prev
    }
  }
}
</script>

<template>
  <el-table :data="items" row-key="filename" max-height="50vh" empty-text="暂无文件，请先上传">
    <el-table-column prop="filename" label="文件名" min-width="200" />
    <el-table-column label="步骤" min-width="320">
      <template #default="{ row }: { row: ImportingItem }">
        <StepsCell :task="row.task" :error="row.error" />
      </template>
    </el-table-column>
    <el-table-column label="状态" width="100">
      <template #default="{ row }: { row: ImportingItem }">
        <el-tag :type="importStateTagType[row.state]">{{ importStateText[row.state] }}</el-tag>
      </template>
    </el-table-column>
    <el-table-column label="操作" width="160">
      <template #default="{ row }: { row: ImportingItem }">
        <el-button
          type="primary"
          size="small"
          :loading="row.state === 'building'"
          @click="startBuild(row)"
        >
          开始构建
        </el-button>
        <!-- 构建中不可删除；删除仅移除前端列表项，不调接口 -->
        <el-button
          v-if="row.state !== 'building'"
          type="danger"
          size="small"
          @click="emit('remove', row)"
        >
          删除
        </el-button>
      </template>
    </el-table-column>
  </el-table>
</template>
