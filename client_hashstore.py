#!/usr/bin/env python3

import socket
import sys
import os
from rich.console import Console
from rich.prompt import Prompt
from rich.table import Table
from rich.panel import Panel

HOST = "127.0.0.1"
PORT = 9000

console = Console()

def recv_line(sock):
    data = b""
    while not data.endswith(b"\n"):
        chunk = sock.recv(1)
        if not chunk:
            break
        data += chunk
    return data.decode().rstrip("\n")

def recv_exact(sock, length):
    data = bytearray()
    while len(data) < length:
        packet = sock.recv(length - len(data))
        if not packet:
            break
        data.extend(packet)
    return bytes(data)

def print_server_response(header):
    if header.startswith("200"):
        console.print(f"[bold green]{header}[/bold green]")
    elif header.startswith("4") or header.startswith("5"):
        console.print(f"[bold red]{header}[/bold red]")
    else:
        console.print(f"[bold yellow]{header}[/bold yellow]")

def list_files(sock):
    sock.sendall(b"LIST\n")

    header = recv_line(sock)
    print_server_response(header)

    if header.startswith("200 OK"):
        parts = header.split()
        if len(parts) >= 3:
            count = int(parts[2])
            
            table = Table(title="Subory")
            table.add_column("Hash", style="cyan", no_wrap=True)
            table.add_column("Popis", style="magenta")

            for _ in range(count):
                line = recv_line(sock)
                try:
                    h, desc = line.split(" ", 1)
                    table.add_row(h, desc)
                except ValueError:
                    table.add_row(line, "")
            
            console.print(table)

def get_file(sock):
    file_hash = Prompt.ask("[cyan]Zadajte hash suboru[/cyan]")
    if not file_hash.strip():
        return
        
    sock.sendall(f"GET {file_hash}\n".encode())

    header = recv_line(sock)
    print_server_response(header)

    if header.startswith("200 OK"):
        parts = header.split(" ", 3)
        length = int(parts[2])
        
        data = recv_exact(sock, length)
        
        default_save_path = f"down_{file_hash}"
        save_path = Prompt.ask("[cyan]Zadajte cestu pre ulozenie (nechajte prazdne pre pouzitie uvodneho prefixu down_)[/cyan]", default=default_save_path)
        
        with open(save_path, "wb") as f:
            f.write(data)
        console.print(f"[bold green]Subor bol uspesne ulozeny do:[/bold green] {save_path}\n")

def upload_file(sock):
    source_choice = Prompt.ask("[cyan]Chcete nahrat subor z disku (1) alebo zadat text z STDIN (2)[/cyan]", choices=["1", "2"], default="1")

    if source_choice == "1":
        filepath = Prompt.ask("[cyan]Zadajte cestu k suboru na nahratie[/cyan]")
        if not os.path.exists(filepath):
            console.print(f"[bold red]Chyba:[/bold red] Subor '{filepath}' neexistuje.\n")
            return
        with open(filepath, "rb") as f:
            data = f.read()
    else:
        console.print("[cyan]Zadajte text (ukoncite stlacenim Ctrl+D na Linux/Mac alebo Ctrl+Z (nasledovane Enter) na Windows):[/cyan]")
        data = sys.stdin.read().encode("utf-8")

    description = Prompt.ask("[cyan]Zadajte popis dat/suboru[/cyan]")

    length = len(data)
    sock.sendall(f"UPLOAD {length} {description}\n".encode())
    sock.sendall(data)

    header = recv_line(sock)
    print_server_response(header)

def delete_file(sock):
    file_hash = Prompt.ask("[cyan]Zadajte hash suboru na zmazanie[/cyan]")
    if not file_hash.strip():
        return
        
    sock.sendall(f"DELETE {file_hash}\n".encode())
    
    header = recv_line(sock)
    print_server_response(header)

def main():
    console.print(Panel.fit("[bold blue]HASHSTORE Klient[/bold blue]", border_style="blue"))
    
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            console.print(f"[yellow]pripajam sa na server {HOST}:{PORT}...[/yellow]")
            sock.connect((HOST, PORT))
            console.print(f"[bold green]pripojene [/bold green]\n")
            
            while True:
                console.print("\n[bold]Moznosti:[/bold]")
                console.print("  [cyan]1[/cyan], [cyan]list[/cyan]   - Zobrazit zoznam suborov")
                console.print("  [cyan]2[/cyan], [cyan]get[/cyan]    - Stiahnut subor")
                console.print("  [cyan]3[/cyan], [cyan]upload[/cyan] - Nahrat subor")
                console.print("  [cyan]4[/cyan], [cyan]delete[/cyan] - Zmazat subor")
                console.print("  [cyan]5[/cyan], [red]exit[/red]   - Ukoncit program")

                choice = Prompt.ask("\n[bold yellow]Vyberte akciu[/bold yellow]").strip().lower()

                if choice in ["1", "list"]:
                    list_files(sock)
                elif choice in ["2", "get"]:
                    get_file(sock)
                elif choice in ["3", "upload"]:
                    upload_file(sock)
                elif choice in ["4", "delete"]:
                    delete_file(sock)
                elif choice in ["5", "exit", "quit", "q"]:
                    console.print("[bold green]Ukoncujem pripojenie[/bold green]")
                    break
                else:
                    console.print("[bold red]Neznama volba, skuste znova.[/bold red]")

    except ConnectionRefusedError:
        console.print(f"[bold red]Chyba:[/bold red] Nepodarilo sa pripojit na server {HOST}:{PORT}.")
    except KeyboardInterrupt:
        console.print("\n[bold yellow]Program ukonceny[/bold yellow]")
    except Exception as e:
        console.print(f"[bold red]Neocakavana chyba:[/bold red] {e}")

if __name__ == "__main__":
    main()



