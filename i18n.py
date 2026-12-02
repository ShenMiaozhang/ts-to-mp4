"""Interface strings and conversion event messages."""

LANGUAGES = {'en': 'English', 'zh_CN': '简体中文'}

MESSAGES = {
    'title': ('TS → MP4', 'TS 转 MP4'),
    'language': ('Interface language', '界面语言'),
    'source': ('Folder:', '文件夹：'),
    'placeholder': ('Choose a folder or drop it here', '选择文件夹，或拖到此处'),
    'select_folder': ('Choose a folder containing TS files', '选择包含 TS 视频的文件夹'),
    'browse': ('Browse…', '浏览…'),
    'subfolders': ('Include subfolders', '包含子文件夹'),
    'workers': ('Parallel jobs', '并行任务'),
    'delete': ('Delete source after clean remux', '无警告封装后删除源文件'),
    'delete_tip': (
        'Source files are kept after retries or FFmpeg warnings.',
        '经过重试或 FFmpeg 报告警告时，保留源文件。',
    ),
    'output_location': ('MP4s are saved beside their source files.', 'MP4 保存到各源文件所在的目录。'),
    'progress': ('Progress', '进度'),
    'start': ('Start conversion', '开始转换'),
    'cancel': ('Cancel', '取消'),
    'idle': ('Ready to convert', '等待转换'),
    'scanning': ('Scanning for TS files…', '正在查找 TS 文件…'),
    'working': ('Converting…', '正在转换…'),
    'active_more': ('{files} and {count} more', '{files} 等 {count} 个文件'),
    'stopping': ('Cancelling…', '正在取消…'),
    'cancelled': ('Batch cancelled', '批次已取消'),
    'finished': ('Batch complete', '批次已完成'),
    'finished_errors': ('Finished with errors. See log.', '处理结束，失败原因见日志'),
    'converted': ('{count} converted', '成功 {count}'),
    'skipped': ('{count} skipped', '跳过 {count}'),
    'failed': ('{count} failed', '失败 {count}'),
    'activity': ('Activity log', '转换日志'),
    'show_log': ('Show log', '查看日志'),
    'hide_log': ('Hide log', '收起日志'),
    'copy_log': ('Copy log', '复制日志'),
    'empty_log': ('Conversion activity will appear here.', '启动转换后，这里会显示处理详情。'),
    'file': ('File', '文件'),
    'state': ('Status', '状态'),
    'method': ('Method', '转换方式'),
    'row_queued': ('Queued', '等待转换'),
    'row_working': ('Converting', '转换中'),
    'row_converted': ('Done', '已完成'),
    'row_skipped': ('Skipped', '已跳过'),
    'row_failed': ('Failed', '失败'),
    'row_cancelled': ('Cancelled', '已取消'),
    'row_not_run': ('Not started', '未处理'),
    'ffmpeg_missing': ('Get FFmpeg', '获取 FFmpeg'),
    'ffmpeg_help': (
        'Add FFmpeg to PATH or put its executable next to this app.',
        '请将 FFmpeg 加入 PATH，或将其可执行文件放在本工具旁边。',
    ),
    'invalid_folder': ('Choose an existing folder to convert.', '请选择一个有效的文件夹。'),
    'confirm_title': ('Delete source files?', '删除源文件？'),
    'confirm_delete': (
        'The original TS will be permanently deleted after a direct remux with no warnings. Continue?',
        '直接无损封装且无警告时，原始 TS 将被永久删除。是否继续？',
    ),
    'confirm': ('Continue', '继续'),
    'dismiss': ('OK', '确定'),
    'no_files': ('No TS files found.', '未找到 TS 文件。'),
    'batch_found': (
        'Found {total} TS files · up to {parallel} parallel jobs.',
        '找到 {total} 个 TS 文件，最多并行处理 {parallel} 个。',
    ),
    'scan_error': ('Could not scan: {error}', '扫描失败：{error}'),
    'file_skipped': ('Skipped {file} (MP4 already exists)', '跳过 {file}（MP4 已存在）'),
    'file_exhausted': (
        'Failed to convert {file}. Source kept.',
        '{file} 转换失败，已保留源文件。',
    ),
    'file_error': (
        'Failed · {file} · source kept · {error}',
        '失败 · {file} · 源文件已保留 · {error}',
    ),
    'source_deleted': ('Deleted original · {file}', '已删除源文件 · {file}'),
    'delete_error': ('Could not delete original · {file} · {error}', '无法删除源文件 · {file} · {error}'),
    'file_done': ('Converted {file} ({method})', '完成 {file}（{method}）'),
    'stream_copy': ('Lossless remux', '无损封装'),
    'repair_copy': ('Repair timestamps and remux', '修复时间戳后封装'),
    'encode_audio': ('Keep video and encode audio', '保留视频、转换音频'),
    'encode_all': ('Encode H.264 + AAC', '重新编码 H.264 + AAC'),
    'attempt': ('[{index}/{total}] {file} · {method}', '[{index}/{total}] {file} · {method}'),
    'attempt_error': (
        'Retry · {file} · {method} exited with code {code}',
        '重试 · {file} · {method}退出码 {code}',
    ),
    'attempt_empty': (
        'Retry · {file} · {method} produced no video frames',
        '重试 · {file} · {method}未生成视频帧',
    ),
    'ffmpeg_warning': ('FFmpeg warning · {file}', 'FFmpeg 警告 · {file}'),
}


def translate(language: str, message: str, **values) -> str:
    index = 1 if language == 'zh_CN' else 0
    if 'method' in values:
        values['method'] = MESSAGES[values['method']][index]
    line = MESSAGES[message][index].format(**values)
    details = values.get('details')
    return f'{line}\n{details}' if details else line
