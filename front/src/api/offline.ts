import type {
  DeleteResponse,
  HasFileResponse,
  TaskListResponse,
  TaskResponse,
  UploadResponse,
} from '../types'
import http from './http'

export const hasFile = (filename: string) =>
  http.post<HasFileResponse, HasFileResponse>('/offline/has_file', null, {
    params: { filename },
  })

export const uploadFile = (file: File) => {
  const form = new FormData()
  form.append('file', file)
  // 大文件上传耗时不定，不设超时，避免请求中断但后端任务已启动
  return http.post<UploadResponse, UploadResponse>('/offline/upload', form, { timeout: 0 })
}

export const getTask = (taskId: string) =>
  http.get<TaskResponse, TaskResponse>(`/offline/task/${taskId}`)

export const getAllTasks = () =>
  http.get<TaskListResponse, TaskListResponse>('/offline/task')

export const deleteFile = (filename: string) =>
  http.post<DeleteResponse, DeleteResponse>('/offline/delete', null, {
    params: { filename },
  })
