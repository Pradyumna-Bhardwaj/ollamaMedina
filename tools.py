"""Tool definitions for the coordination agent.

Each tool is a stub: it validates its arguments against a schema and returns a
JSON-serializable dict describing the action that *would* be taken. Nothing is
executed against a wallet, ledger, or database.
"""
from langchain_core.tools import tool


@tool
def send_funds(to: str, amount: float, asset: str = "USD") -> dict:
    """Send funds from the coordinated wallet to a recipient.

    Args:
        to: Recipient wallet address or account identifier.
        amount: Amount of the asset to send.
        asset: Asset or currency code to send, e.g. USD, ETH, BTC.
    """
    return {
        "action": "send_funds",
        "to": to,
        "amount": amount,
        "asset": asset,
    }


@tool
def receive_funds(sender: str, amount: float, asset: str = "USD") -> dict:
    """Record an expected incoming payment to the coordinated wallet.

    Args:
        sender: Wallet address or account identifier the funds are expected from.
        amount: Amount of the asset expected.
        asset: Asset or currency code expected, e.g. USD, ETH, BTC.
    """
    return {
        "action": "receive_funds",
        "sender": sender,
        "amount": amount,
        "asset": asset,
    }


@tool
def add_signer(signer: str, name: str = "") -> dict:
    """Add a new signer to the multisig wallet.

    Args:
        signer: Wallet address or identifier of the signer to add.
        name: Optional human-readable label for the signer.
    """
    return {
        "action": "add_signer",
        "signer": signer,
        "name": name,
    }


@tool
def remove_signer(signer: str) -> dict:
    """Remove an existing signer from the multisig wallet.

    Args:
        signer: Wallet address or identifier of the signer to remove.
    """
    return {
        "action": "remove_signer",
        "signer": signer,
    }


@tool
def change_threshold(new_threshold: int) -> dict:
    """Change the number of signatures required to approve a wallet transaction.

    Args:
        new_threshold: New signature threshold required for approval.
    """
    return {
        "action": "change_threshold",
        "new_threshold": new_threshold,
    }


ALL_TOOLS = [send_funds, receive_funds, add_signer, remove_signer, change_threshold]
