<script setup lang="ts">
import { nextTick, onMounted, ref, watch } from 'vue'
import { nodeText, statusTagType, statusText } from '../labels'
import type { Task } from '../types'

const props = defineProps<{ task: Task | null; error?: string }>()

const MAX_HEIGHT = 96 // 与 max-h-24 一致
const content = ref<HTMLElement>()
const overflowing = ref(false)
const expanded = ref(false)

function measure() {
  overflowing.value = (content.value?.scrollHeight ?? 0) > MAX_HEIGHT
}

onMounted(measure)
watch(() => [props.task, props.error], () => nextTick(measure))
</script>

<template>
  <div class="py-1">
    <div ref="content" class="text-sm" :class="expanded ? '' : 'max-h-24 overflow-hidden'">
      <p v-if="error" class="text-red-500">{{ error }}</p>
      <p v-if="!task?.steps.length" class="text-gray-400">暂无步骤信息</p>
      <div
        v-for="step in task?.steps ?? []"
        :key="step.node_name"
        class="flex items-center gap-2 py-1"
      >
        <span class="w-32 shrink-0">{{ nodeText[step.node_name] ?? step.node_name }}</span>
        <el-tag size="small" :type="statusTagType[step.status]">
          {{ statusText[step.status] }}
        </el-tag>
        <span v-if="step.end" class="text-gray-400">{{ (step.end - step.start).toFixed(2) }}s</span>
        <span v-for="(e, i) in step.errors" :key="i" class="text-red-500">{{ e }}</span>
      </div>
    </div>
    <el-button v-if="overflowing" link type="primary" size="small" @click="expanded = !expanded">
      {{ expanded ? '收起' : '展开' }}
    </el-button>
  </div>
</template>
