<script setup lang="ts">
import { ElMessageBox } from 'element-plus'
import { computed, ref, watch } from 'vue'
import { deleteFile } from '../api/offline'
import { statusTagType, statusText } from '../labels'
import type { Task } from '../types'
import StepsCell from './StepsCell.vue'

const props = defineProps<{ tasks: Task[] }>()
const emit = defineEmits<{ refresh: [] }>()

const pageSize = 10
const page = ref(1)
const pageCount = computed(() => Math.max(1, Math.ceil(props.tasks.length / pageSize)))
// 删除/刷新后总页数变小时，把当前页夹回有效范围并回写，避免列表再变长时跳回旧页
watch(pageCount, (n) => {
  if (page.value > n) page.value = n
})
const pagedTasks = computed(() =>
  props.tasks.slice((page.value - 1) * pageSize, page.value * pageSize),
)

async function remove(task: Task) {
  try {
    await ElMessageBox.confirm(`确定删除文件「${task.filename}」吗？删除后不可恢复`, '提示', {
      type: 'warning',
    })
  } catch {
    return
  }
  try {
    await deleteFile(task.filename!)
    emit('refresh')
  } catch {
    // 拦截器已提示错误
  }
}
</script>

<template>
  <el-table :data="pagedTasks" row-key="filename" max-height="50vh" empty-text="暂无已导入文件">
    <el-table-column prop="filename" label="文件名" min-width="200" />
    <el-table-column label="步骤" min-width="320">
      <template #default="{ row }: { row: Task }">
        <StepsCell :task="row" />
      </template>
    </el-table-column>
    <el-table-column label="状态" width="100">
      <template #default="{ row }: { row: Task }">
        <el-tag :type="statusTagType[row.status]">{{ statusText[row.status] }}</el-tag>
      </template>
    </el-table-column>
    <el-table-column label="操作" width="120">
      <template #default="{ row }: { row: Task }">
        <el-button type="danger" size="small" @click="remove(row)">删除</el-button>
      </template>
    </el-table-column>
  </el-table>
  <el-pagination
    class="mt-4 justify-end"
    layout="total, prev, pager, next"
    :total="tasks.length"
    :page-size="pageSize"
    :current-page="page"
    @current-change="page = $event"
  />
</template>
