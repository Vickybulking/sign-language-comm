import os
import numpy as np
root = 'data'
if not os.path.exists(root):
    print('No data folder')
else:
    for d in sorted(os.listdir(root)):
        p = os.path.join(root, d)
        if os.path.isdir(p):
            files = [f for f in os.listdir(p) if f.endswith('.npy')]
            print(f'{d}: {len(files)} file(s)')
            for f in files[:5]:
                try:
                    a = np.load(os.path.join(p, f))
                    print('  ', f, a.shape)
                except Exception as e:
                    print('  ', f, 'load error', e)
