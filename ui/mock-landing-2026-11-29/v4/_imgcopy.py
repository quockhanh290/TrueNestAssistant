"""Chep anh nguon (app_shots/*, bi .gitignore 'ui/**/*.jpg') vao webapp/static/landing/img.
Thieu nguon thi BO QUA va in ro; chi loi neu dich cung khong co (anh dich nam trong git)."""
import shutil, pathlib


def copy_or_skip(src, dst):
    src, dst = pathlib.Path(src), pathlib.Path(dst)
    if src.exists():
        shutil.copy(src, dst)
        return True
    if not dst.exists():
        raise FileNotFoundError('thieu ca nguon %s lan dich %s' % (src, dst))
    print('  bo qua chep (khong co nguon, dung ban da commit):', dst.name)
    return False
