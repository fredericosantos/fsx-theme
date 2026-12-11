import torch
import math
from torch.optim import Optimizer
from torch.optim import Adam, SGD, RAdam



def initialize_optimizer(
    params,
    optimizer: ["Adam", "RAdam", "SGD", "Lion", "LionM"],
    lr: float,
    betas: tuple = (0.9, 0.99),
    momentum: float = 0.9,
    dampening: float = 0,
    weight_decay: float = 0.0,
    differentiable: bool = True,
):
    match optimizer:
        case "Adam":
            return Adam(params, lr=lr, betas=(betas[0], betas[1]))
        case "RAdam":
            return RAdam(params, lr=lr, betas=(betas[0], betas[1]))
        case "SGD":
            return SGD(params, lr=lr, momentum=momentum, dampening=dampening)
        case "Lion":
            return Lion(params, lr=lr, betas=(betas[0], betas[1]))
        case "LionM":
            return LionM(
                params,
                lr=lr,
                betas=(betas[0], betas[1]),
                momentum=momentum,
                dampening=dampening,
            )
        case _:
            raise ValueError(f"Unknown optimizer type: {optimizer}")


class Lion(Optimizer):
    r"""Implements Lion algorithm."""

    def __init__(
        self,
        params,
        lr=1e-4,
        betas=(0.9, 0.99),
        weight_decay=0.0,
        differentiable: bool = True,
    ):
        """Initialize the hyperparameters.

        Args:
          params (iterable): iterable of parameters to optimize or dicts defining
            parameter groups
          lr (float, optional): learning rate (default: 1e-4)
          betas (Tuple[float, float], optional): coefficients used for computing
            running averages of gradient and its square (default: (0.9, 0.99))
          weight_decay (float, optional): weight decay coefficient (default: 0)
        """

        if not 0.0 <= lr:
            raise ValueError("Invalid learning rate: {}".format(lr))
        if not 0.0 <= betas[0] < 1.0:
            raise ValueError("Invalid beta parameter at index 0: {}".format(betas[0]))
        if not 0.0 <= betas[1] < 1.0:
            raise ValueError("Invalid beta parameter at index 1: {}".format(betas[1]))
        defaults = dict(
            lr=lr, betas=betas, weight_decay=weight_decay, differentiable=differentiable
        )
        super().__init__(params, defaults)

    @torch.no_grad()
    def step(self, closure=None):
        """Performs a single optimization step.

        Args:
          closure (callable, optional): A closure that reevaluates the model
            and returns the loss.

        Returns:
          the loss.
        """
        loss = None
        if closure is not None:
            with torch.enable_grad():
                loss = closure()

        for group in self.param_groups:
            for p in group["params"]:
                if p.grad is None:
                    continue

                p: torch.Tensor

                # Perform stepweight decay
                p.data.mul_(1 - group["lr"] * group["weight_decay"])

                grad = p.grad
                state = self.state[p]
                # State initialization
                if len(state) == 0:
                    # Exponential moving average of gradient values
                    state["exp_avg"] = torch.zeros_like(p)

                exp_avg: torch.Tensor = state["exp_avg"]
                beta1, beta2 = group["betas"]

                # Weight update
                update = exp_avg * beta1 + grad * (1 - beta1)

                threshold = 0.1

                # Calculate the sign of the update with a threshold
                update = torch.sign(update)
                # mask = torch.abs(grad) < threshold
                # update[mask] = 0

                p.add_(update, alpha=-group["lr"])
                # Decay the momentum running average coefficient
                exp_avg.mul_(beta2).add_(grad, alpha=1 - beta2)

        return loss
    

class LionM(Optimizer):
    def __init__(
        self,
        params,
        lr=1e-4,
        betas=(0.9, 0.99),
        weight_decay=0.0,
        momentum=0.9,
        dampening=0,
        differentiable: bool = True,
    ):
        defaults = dict(
            lr=lr,
            betas=betas,
            weight_decay=weight_decay,
            momentum=momentum,
            dampening=dampening,
            differentiable=differentiable,
        )
        super().__init__(params, defaults)

    @torch.no_grad()
    def step(self, closure=None):
        loss = None
        if closure is not None:
            with torch.enable_grad():
                loss = closure()

        for group in self.param_groups:
            for p in group["params"]:
                if p.grad is None:
                    continue

                grad = p.grad
                state = self.state[p]
                if len(state) == 0:
                    state["exp_avg"] = torch.zeros_like(p)
                    state["momentum_buffer"] = torch.zeros_like(
                        p
                    )  # Initialize the momentum buffer

                exp_avg = state[[[[[["exp_avg"]]]]]]
                buf = state["momentum_buffer"]  # Momentum term
                beta1, beta2 = group["betas"]
                momentum = group["momentum"]
                dampening = group["dampening"]

                # Momentum update
                buf.mul_(momentum).add_(
                    grad, alpha=1 - dampening
                )  # buf = buf*momentum + (1-dampening)*grad

                # Weight decay
                p.data.mul_(1 - group["lr"] * group["weight_decay"])

                # Weight update (original Lion update)
                update = exp_avg * beta1 + grad * (1 - beta1)
                update_with_momentum = update + buf
                p.add_(torch.sign(update_with_momentum), alpha=-group["lr"])

                # Update the running average of the gradient
                exp_avg.mul_(beta2).add_(grad, alpha=1 - beta2)

        return loss


import json
import os
from typing import Literal

from tokenizers import CharBPETokenizer, ByteLevelBPETokenizer
from transformers import RobertaTokenizerFast


class Tokenizer:
    def __init__(self):
        self._tokenizer: ByteLevelBPETokenizer | RobertaTokenizerFast

    # TODO: look up how to add custom special tokens
    def train(
        self,
        dataset_path: str,
        vocab_size: int = 52_000,
        min_frequency: int = 2,
        special_tokens: list[str] = [
            "<s>",  # beginning of sentence
            "<pad>",  # padding at the end
            "</s>",  # end of sentence
            "<mask>",
        ],
    ):
        def CustomDataLoader(dataset_path: str):
            dataset = f"{dataset_path}/train_model.jsonl"
            with open(dataset) as f:
                for line in f:
                    yield json.loads(line)["text"]

        self._tokenizer = ByteLevelBPETokenizer()
        self._tokenizer.train_from_iterator(
            iterator=CustomDataLoader(dataset_path),
            vocab_size=vocab_size,
            min_frequency=min_frequency,
            special_tokens=special_tokens,
        )

    def save(self, tokenizer_path: str):
        os.makedirs(tokenizer_path, exist_ok=True)
        self._tokenizer.save_model(tokenizer_path)
        self._tokenizer.save(f"{tokenizer_path}/tokenizer.json")

    def load(self, tokenizer_path: str, max_len: int = 512):
        self._tokenizer = RobertaTokenizerFast.from_pretrained(
            tokenizer_path, max_len=max_len
        )

    def convert_ids_to_tokens(self, input_id, skip_special_tokens: bool = False):
        return self._tokenizer.convert_ids_to_tokens(input_id, skip_special_tokens)

    def encode(self, text: str, padding: Literal["max_length"]):
        return self._tokenizer.encode(text, padding=padding)
    

model = Tokenizer()
model.train("data/tokenizers/openappsec-waf")