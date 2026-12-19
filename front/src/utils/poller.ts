export interface Poller {
  stop: () => void
  finished: Promise<'stopped' | 'timeout'>
}

// 轮询器：tick 返回 false 提前结束；默认间隔 2s、超时 10 分钟
export function poll(tick: () => Promise<boolean>, interval = 2000, timeout = 600000): Poller {
  let timer = 0
  let stopped = false
  let resolve!: (value: 'stopped' | 'timeout') => void
  const finished = new Promise<'stopped' | 'timeout'>((r) => (resolve = r))
  const deadline = Date.now() + timeout

  const stop = () => {
    if (stopped) return
    stopped = true
    clearTimeout(timer)
    resolve('stopped')
  }

  const run = async () => {
    if (stopped) return
    if (Date.now() >= deadline) {
      stopped = true
      resolve('timeout')
      return
    }
    let cont = false
    try {
      cont = await tick()
    } catch {
      cont = false
    }
    if (stopped) return
    if (!cont) {
      stop()
      return
    }
    timer = window.setTimeout(run, interval)
  }
  void run()

  return { stop, finished }
}
