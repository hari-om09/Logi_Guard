import torch
from torch.utils.data import Dataset
import pandas as pd

class MMBTDataset(Dataset):
    def __init__(self, pickle_path, max_mouse_len=200, max_trans_len=10):
        self.df = pd.read_pickle(pickle_path)
        self.max_mouse_len = max_mouse_len
        self.max_trans_len = max_trans_len
        self.mouse_pad_idx = 900
        self.trans_pad_idx = 1600 # Higher than our 1500 price bins

    def _pad(self, seq, max_len, pad_idx):
        if len(seq) > max_len: return seq[:max_len]
        return seq + [pad_idx] * (max_len - len(seq))

    def __len__(self):
        return len(self.df)

    def __getitem__(self, idx):
        row = self.df.iloc[idx]
        
        mouse_seq = self._pad(row['mouse_seq'], self.max_mouse_len, self.mouse_pad_idx)
        price_seq = self._pad(row['price_seq'], self.max_trans_len, self.trans_pad_idx)
        time_seq = self._pad(row['time_seq'], self.max_trans_len, self.trans_pad_idx)
        
        return {
            'mouse': torch.tensor(mouse_seq, dtype=torch.long),
            'price': torch.tensor(price_seq, dtype=torch.long),
            'time': torch.tensor(time_seq, dtype=torch.long),
            'label': torch.tensor(row['label'], dtype=torch.float32)
        }