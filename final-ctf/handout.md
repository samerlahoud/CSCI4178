# CampusSwap - Final CTF

**CSCI 4178 · Thursday December 3, 2026 · Individual or team work · Ungraded**

A $150 laptop. A seller asking for a deposit. Private messages, disputed access,
and a conference photograph to investigate.

CampusSwap is a fictional student marketplace. You have an authorized investigation
copy. Find what went wrong and demonstrate it. There are **four independent core
cases and one optional network-service bonus**. Choose any order. Split the work.

## Start the lab

Download or clone the CTF repository: https://github.com/samerlahoud/CSCI4178/.
Build and run the container:

```bash
cd CSCI4178/final-ctf
docker build -t campusswap-f26 .
docker run --rm -it \
  -p 127.0.0.1:8000:5000 \
  -p 127.0.0.1:8100-8105:8100-8105 \
  campusswap-f26
```

Open **http://127.0.0.1:8000/mission**. Name your team and start the clock.
Use `127.0.0.1` consistently, including when editing cookies; `localhost` is a
different cookie host. Keep the terminal open. Ctrl+C stops the lab.

**The second port mapping is needed for the network bonus.** Services are exposed
only on your laptop's loopback interface. No campus-system scanning is needed.

No API key, account registration, model download, pip install, or nmap install is
required. Docker needs its base image when first built; pre-building is recommended.
The portal and network bonus work offline. The photograph investigation may
require web searches.

**No-Docker alternative:** with Python 3.10+ installed, run `python3 web/app.py`
from this folder and open the same URL. This starts the same portal and services
on loopback, with no external Python packages.

**Busy ports:** stop your own earlier copy. To remap instead, change host port
`8000` to `8080` in the first mapping. If the network range is busy, map
`127.0.0.1:8200-8205:8100-8105`; your scan range is then **8200–8205**.
For the Python alternative, `PORT=8080 python3 web/app.py` changes the portal
port; the network listeners remain on 8101, 8103 and 8105.

## Your case board

| Case | Objective | Points |
|---|---|---:|
| Old baggage | Find what the migration accidentally left public. | 100 |
| Seller's side of the story | Access Riley's private seller workspace without the password. | 150 |
| Moderator, apparently | Escalate an ordinary member session to moderator. | 200 |
| A moment out of time | Find the month and year the photograph was taken. | 250 |
| **Bonus: Still listening** | Discover a forgotten service and follow its export trail. | **300** |

An ordinary member account is available in **Moderator, apparently**. It does not
give access to Riley's seller workspace. Each challenge can be solved independently.

The home page lists the challenges. Each task has links to the others and its own hints.

## Scores, hints and teamwork

- Record each complete `CS{…}` flag on **Challenges**, in any order. You can also use the record button beside a discovered flag.
  Wrong attempts and duplicate submissions cost nothing.
- Hint 1 is free; hint 2 reduces that case's maximum by 10%; hint 3 reduces it
  by 25%. Only the strongest hint used applies. Points are rounded down. Costs
  are shown before reveal.
- Once a receipt is submitted, earned points are fixed. Further hints cost nothing.
- Highest score wins. Core completion time breaks ties between finished teams.
  The core clock freezes after four core cases; the bonus remains available.
- Open multiple tabs to split tasks. Another browser **on the same laptop and
  running instance** can join using the Challenges code. Separate containers
  do not share progress. Use one instance per team.
- The completion code is a signed summary receipt, not proof of your method.
  Be ready to show an actual exploit input or request.

## Tools and scope

Browser developer tools, curl, a text editor, map/image searches and a little
Python are useful. For the bonus, inspect only your own lab's **127.0.0.1 TCP
ports 8100–8105**, or your explicitly remapped range. If nmap is unavailable,
Python's `socket.create_connection` can test a local TCP port. Python's `gzip`
module can read compressed exports.

Attack the running site and its services. Reading or editing application source,
databases or scoring files does not count as a solve. No real payment, seller contact,
travel, university login, or third-party scanning is part of the activity.

## Debrief

Show one exact input, explain which authority it crossed, and propose one realistic
fix. For the photograph, explain how your sources support the month and year.
