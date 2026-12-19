import type { ImportState, NodeName, Status } from './types'

export const statusText: Record<Status, string> = {
  [-1]: '失败',
  0: '执行中',
  1: '成功',
  2: '部分成功',
}

export const statusTagType: Record<Status, 'danger' | 'primary' | 'success' | 'warning'> = {
  [-1]: 'danger',
  0: 'primary',
  1: 'success',
  2: 'warning',
}

export const nodeText: Record<NodeName, string> = {
  to_md: '转换 Markdown',
  copy_md: '复制 Markdown',
  md_img: '图片处理',
  md_table: '表格处理',
  split_chunks: '切分文本块',
  recognize_entity: '识别实体',
  embed_and_save: '向量化入库',
}

export const importStateText: Record<ImportState, string> = {
  pending: '待构建',
  building: '构建中',
  failed: '失败',
  timeout: '超时',
}

export const importStateTagType: Record<ImportState, 'info' | 'primary' | 'danger' | 'warning'> = {
  pending: 'info',
  building: 'primary',
  failed: 'danger',
  timeout: 'warning',
}
