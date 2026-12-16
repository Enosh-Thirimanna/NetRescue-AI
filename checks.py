"""Read-only child process. The desktop enforces a deadline for the whole run."""
import ipaddress
import json
import os
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def network():
    if os.name != 'nt':
        return 'Windows only', None
    script = """
    $ErrorActionPreference='Stop'
    $up=@(Get-NetAdapter | Where-Object Status -eq 'Up')
    $cfg=Get-NetIPConfiguration | Where-Object {$_.IPv4DefaultGateway -and $_.NetAdapter.Status -eq 'Up'} | Select-Object -First 1
    @{count=$up.Count; gateway=($cfg.IPv4DefaultGateway | Select-Object -First 1).NextHop} | ConvertTo-Json -Compress
    """
    res = subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],
                         capture_output=True,timeout=7,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    data=json.loads(res.stdout)
    return data['count'],data['gateway']


def tcp(ip,port):
    try:
        with socket.create_connection((ip,port),timeout=2):
            return 'Open'
    except ConnectionRefusedError:
        return 'Refused'
    except TimeoutError:
        return 'Timeout'
    except OSError:
        return 'Unavailable'


def run(host,port,direct='',reference=None):
    from monitor import ping
    events=[]
    def check(name,fn):
        start=time.monotonic()
        try:
            result=fn()
        except socket.gaierror:
            result='Lookup failed'
        except (OSError,ValueError,KeyError,subprocess.SubprocessError) as exc:
            result='Unknown ('+type(exc).__name__+')'
        events.append([name,str(result),now(),round(1000*(time.monotonic()-start))])
        return result

    def echo(ip):
        ms=ping(ip)
        return 'No reply' if ms is None else f'{ms:g} ms'

    try:
        ip=str(ipaddress.ip_address(host))
        check('Name lookup',lambda:'Skipped (IP address)')
    except ValueError:
        ip=check('Name lookup',lambda:socket.getaddrinfo(host,port,type=socket.SOCK_STREAM)[0][4][0])
    try:
        address=ipaddress.ip_address(ip)
    except ValueError:
        address=None
    if address and address.is_loopback:
        check('Adapter',lambda:'Skipped (loopback)')
    else:
        info=check('Adapter',network)
        if isinstance(info,tuple):
            events[-1][1]=f'{info[0]} up'
            if info[1]:
                gateway=str(ipaddress.IPv4Address(info[1]))
                check('Gateway '+gateway,lambda:echo(gateway))
            else:
                check('Gateway',lambda:'Unknown (no IPv4 gateway)')
    check('Ping',lambda:echo(ip) if address else 'Skipped (no address)')
    check('TCP',lambda:tcp(ip,port) if address and port else 'Skipped (no port or address)')
    if direct and port:
        check('Known IP '+direct,lambda:tcp(str(ipaddress.ip_address(direct)),port))
    if reference:
        peer,p=reference
        check(f'Reference {peer} port {p}',lambda:tcp(peer,p))
    return events


def explain(kind,events):
    values={e[0]:e[1] for e in events}
    def get(prefix):
        return next((v for k,v in values.items() if k.startswith(prefix)),'')
    service=get('TCP')
    echo=get('Ping')
    answered=echo.endswith(' ms')
    reachable=answered or service in ('Open','Refused')
    failed=get('Name lookup')=='Lookup failed'
    if failed and get('Known IP')=='Open':
        return ['Name resolution issue','The name failed but the same port accepted a connection at the known IP.',
                'Verify the spelling and the expected IP with the administrator. Then check resolver settings.']
    if get('Adapter')=='0 up':
        if reachable or get('Reference')=='Open' or get('Gateway').endswith(' ms'):
            return ['Inconclusive','Adapter and connection results disagree.','Repeat the checks and identify the active interface.']
        return ['Possible local connectivity issue','No active adapter was reported. VPN and virtual interfaces may affect this result.',
                'Check the cable or Wi-Fi status first. Repeat before investigating the remote service.']
    if failed:
        return ['Inconclusive','Name lookup failed without a successful direct comparison.',
                'Check the name. Compare with a registered IP for this same service.']
    if service=='Refused' or (answered and service=='Timeout'):
        return ['Service unavailable or filtered','The port refused the connection or timed out while the host responded.',
                '1. Verify the configured port and whether the service is listening.  2. Ask the administrator to check access rules.']
    if echo=='No reply' and service=='Open':
        return ['TCP reachable despite missing ping','The TCP connection succeeded. ICMP may be filtered.',
                'Check the ICMP policy. Do not infer a power failure.']
    if echo=='No reply' and get('Gateway').endswith(' ms') and service=='Timeout':
        return ['Possible endpoint path issue','Gateway replied but the target gave no ping response and TCP timed out.',
                'Confirm the target address and link. Then check the route and filtering policy.']
    if kind in ('High latency','Packet loss'):
        return [kind+' recorded', 'A single fresh ping cannot establish the cause of the incident.',
                'Compare repeated measurements in History with the gateway and an approved peer.']
    if service=='Open' or (answered and kind=='No ping reply'):
        return ['Symptom not reproduced','The current check succeeded. This does not establish the original cause.',
                'Compare the incident time with service logs. Monitoring confirms recovery separately.']
    return ['Inconclusive','Available results do not isolate one cause.',
            'Confirm the address, compare an authorized reference and repeat. Ping silence alone cannot establish an outage.']


if __name__=='__main__':
    print(json.dumps(run(*json.loads(sys.argv[1]))))


def ranked(title,events):
    """Order inspection hypotheses without assigning invented probabilities."""
    data={e[0]:e[1] for e in events}
    if title.startswith('Service unavailable'):
        if data.get('TCP')=='Refused':
            return ['No listener at the configured port — connection refused.',
                    'A policy rejecting the connection is also possible.']
        return ['TCP path filtering or packet loss — ping replied while TCP timed out.',
                'An unresponsive service is another possibility.']
    if title.startswith('Name resolution'):
        return ['Hostname or resolver issue — lookup failed but direct TCP worked.']
    if title.startswith('Possible local'):
        return ['Local adapter or link issue — no adapter reported up.']
    if title.startswith('Possible endpoint'):
        return ['Target path or link issue — gateway replied but TCP and ping did not.',
                'Target filtering could produce the same symptoms.']
    if title.startswith('TCP reachable'):
        return ['ICMP filtering or missed reply — TCP still responded.']
    return []
