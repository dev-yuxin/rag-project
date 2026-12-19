// 镜像 server/src/type.py

export type Status = -1 | 0 | 1 | 2 // -1 失败 0 执行中 1 成功 2 部分成功

export type NodeName =
  | 'to_md'
  | 'copy_md'
  | 'md_img'
  | 'md_table'
  | 'split_chunks'
  | 'recognize_entity'
  | 'embed_and_save'

export interface Step {
  node_name: NodeName
  start: number // 秒级时间戳（含小数）
  end: number // 0 表示还未结束
  status: Status
  errors: string[]
}

export interface Task {
  task_id: string
  filename?: string
  status: Status
  steps: Step[]
  deleted?: boolean
}

export interface HasFileResponse {
  success: boolean
  message: string
  is_running: boolean | null
  is_existed: boolean | null
}

export interface UploadResponse {
  success: boolean
  message: string
  task_id: string | null
}

export interface TaskResponse {
  success: boolean
  message: string
  task: Task | null
}

export interface TaskListResponse {
  success: boolean
  message: string
  task_list: Task[] | null
}

export interface DeleteResponse {
  success: boolean
  message: string
}

// 正在导入列表项（前端内存态，刷新页面丢失）
export type ImportState = 'pending' | 'building' | 'failed' | 'timeout'

export interface ImportingItem {
  file: File
  filename: string
  state: ImportState
  task: Task | null
  error: string
}
