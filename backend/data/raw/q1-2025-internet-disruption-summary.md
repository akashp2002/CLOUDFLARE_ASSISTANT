---
title: New year, no shutdowns: the Q1 2025 Internet disruption summary
url: https://blog.cloudflare.com/q1-2025-internet-disruption-summary/
date: 2025-04-22
---

# New year, no shutdowns: the Q1 2025 Internet disruption summary

This post is also available in Deutsch, Español, Français, 日本語, 한국어, 繁體中文, 简体中文, and Nederlands.

Cloudflare’s __network__ spans more than 330 cities in over 125 countries, where we interconnect with over 13,000 network providers in order to provide a broad range of services to millions of customers. The breadth of both our network and our customer base provides us with a unique perspective on Internet resilience, enabling us to observe the impact of Internet disruptions at both a local and national level, as well as at a network level.

As we have noted in the past, this post is intended as a summary overview of observed and confirmed disruptions, and is not an exhaustive or complete list of issues that have occurred during the quarter. A larger list of detected traffic anomalies is available in the __Cloudflare Radar Outage Center__. Note that both bytes-based and request-based traffic graphs are used within the post to illustrate the impact of the observed disruptions — the choice of metric was generally made based on which better illustrated the impact of the disruption.

In the first quarter of 2025, we observed a significant number of Internet disruptions due to __cable damage__ and __power outages__. __Severe storms__ caused outages in Ireland and Réunion, and an __earthquake__ caused ongoing connectivity issues in Myanmar. Russian networks were taken offline by a reported __cyberattack__ and purported __technical problems__, while a __fire__ took a telecom provider in Haiti offline briefly. In Q4 2024, we observed only a __single government-directed Internet shutdown__, and this quarter, **no such shutdowns were observed**. Unfortunately, this is an unusual occurrence, and in the three-year history of this blog post series, has only occurred previously in __Q4 2023__ and __Q1 2022__. 

## Submarine and terrestrial cable damage

### Pakistan

Just after the new year, Internet connectivity in __Pakistan__ was disrupted by a fault in the __AAE-1 submarine cable__. According to a January 2 __alert__ published on social media by the Pakistan Telecommunications Authority, the cable fault occurred near __Qatar__, and would likely impact user experience across the country. Because there are seven submarine cables carrying international Internet traffic to/from Pakistan, the loss of AAE-1 did not cause an observable outage. However, the impact of the disruption was visible in the __bandwidth__ and __latency__ graphs for Pakistan. On January 2 and 3, median latency peaked at around 125 ms, up from a pre-disruption median of approximately 80 ms. Concurrent drops in bandwidth were observed, with media download speeds dropping to around 6 Mbps from a pre-disruption media of around 9 Mbps. In an __“Important Update”__ posted to their Instagram account, __Pakistan Telecom (PTCL, AS17557)__ also highlighted the potential for “slow browsing” — the __Internet Quality graphs for that network__ show similarly-timed shifts in median bandwidth and latency.

__Pakistan__ is currently connected to seven submarine cables, with two additional connections on the way in 2026. This connection diversity means that damage to or an issue with one cable will likely have minimal impact on Internet availability within the country, as traffic can be re-routed across other paths.

### Syria

According to an __announcement__ from the Syrian Ministry of Communications, a widespread Internet outage spanning January 23-24 was caused by sabotage that damaged two fiber optic cables that run along the highway between Damascus and Homs. The graphs below show that both __HTTP__ and __DNS__ request traffic from __Syria__ dropped to near zero between 00:30 and 03:30 local time on January 24 (21:30 on January 23 - 00:30 on January 24 UTC). Traffic began recovering shortly thereafter, and returned to expected levels by 09:00 local time (06:00 UTC). __Announced IPv4 address space for the country__, almost exclusively from __Syria Telecom (AS29256)__, also saw an approximately 90% drop during this period, which suggests that these fiber cuts caused a significant amount of Syria Telecom’s network to become unreachable during the incident.

Echoing the disruption above, __Syria__ experienced another Internet outage on March 25, again caused by sabotage that damaged fiber optic cables. According to an __announcement__ from the Syrian Ministry of Communications, the damage occurred in the Maaloula and Hasiya regions, resulting in a near complete outage between 03:00 - 13:15 local time (00:00 - 10:15 UTC). Similar to the January outage, the graphs below show a near complete loss of __HTTP__ request traffic and a significant loss of __announced IPv4 address space__.

Somewhat paradoxically, __DNS request volume from Syria__ was elevated during this outage, in contrast to the behavior observed during the January event. It isn’t clear what drove the additional traffic to Cloudflare’s __1.1.1.1 DNS resolver__ in this case.

### Nepal

In early February, several Internet providers in __Nepal__ saw services disrupted when Indian provider __Bharti Airtel (AS9498)__ went offline. __AS23752 (Nepal Telecom)__, __AS17501 (Worldlink Communications)__, __AS139922 (Dishhome Fibernet)__, __AS45650 (Vianet Communications)__, and __AS38565 (Ncell)__, who all have Airtel as an upstream provider or peer, saw traffic disrupted between 21:00 - 22:30 local time (15:15 - 16:45 UTC) on February 2.

Published reports disagree on the underlying cause of the Airtel issue, with one source claiming that it was related to an __ongoing payment dispute__, while another claims that it was due to reported __fiber cuts__ in Airtel’s network.

## Widespread power outages

### Angola

__Eleven provinces__ in __Angola__ lost electrical power on January 6 __due to__ an interruption in the North and Center Interconnected System, according to the __National Electricity Transmission Network (RNT)__. The widespread power outage disrupted Internet connectivity across the country, leading to a drop in traffic between 14:45 - 22:00 local time (13:45 - 21:00 UTC). __Published reports__ said that RNT was investigating the cause of the power outage, but no subsequent information was available confirming a specific cause.

### Sri Lanka

Monkey business at the Pandura electrical substation caused an island-wide power outage in __Sri Lanka__ on February 9. More seriously, __a monkey coming into contact with a grid transformer__ caused the power outage, which resulted in a multi-hour disruption to Internet traffic from the country. Traffic initially dropped around 11:30 local time (06:00 UTC), and recovered by around 21:00 local time (15:30 UTC). The graph below for __AS18001 (Dialog)__, a major Sri Lankan network services provider, illustrates the impact on traffic.

### Chile

On February 25, a __massive power outage__ in __Chile__ __reportedly impacted__ 98.5% of the country. A __published report__ noted that there was an interruption in the power supply from Arica to the Los Lagos region, caused by a disconnection of the 500 kV transmission system in the Norte Chico. The power outage resulted in an immediate and significant drop in Internet traffic, as seen at a country level, as well at a network level, as shown in the graphs below. Traffic initially fell at around 14:15 local time (18:15 UTC) and recovered to expected levels approximately 12 hours later, around 02:00 local time (06:00 UTC). It was __reported__ that as of an hour after traffic had recovered, approximately 94% of customers had power restored.

### Honduras

A ground fault at the 15 de Septiembre electrical substation in __El Salvador__ was __reportedly__ the cause of a power outage that resulted in a multi-hour Internet disruption in __Honduras__ on March 1. The Regional Operator Entity (OER) __stated__ that the failure occurred at 09:22 local time (15:22 UTC), which resulted in traffic from the country dropping by about half. The disruption to Internet connectivity was relatively short-lived, as traffic returned to expected levels approximately two hours later.

### Cuba

According to an __X post from @EnergiasMinasCub__ (the Cuban state agency responsible for promoting the sustainable development of the country's energy, geological, and mining sectors), at around 20:15 local time on March 14 (00:15 UTC on March 15) “*a failure at the Diezmero substation caused a significant loss of generation in the west of #Cuba and with it the failure of the National Electric System, SEN*”. This widespread power outage resulted in an immediate drop in request traffic from __Cuba__. Over the following two days, X posts from @EnergiasMinasCub, __@OSDE_UNE__ (the Cuban Electric Union), and __@ETECSA_Cuba__ (the Cuban Telecommunications Company) kept impacted subscribers apprised of the status of ongoing repairs. Traffic levels returned to expected levels around 20:00 local time on March 16 (00:00 on March 17 UTC), two full days after the incident began.

### Panama

An explosion and fire at the La Chorrera Thermoelectric Power Plant in __Panama__ caused a __massive power outage__ across the country, starting at 23:40 local time on March 15 (04:40 on March 16 UTC). As expected, traffic dropped immediately, as seen in the HTTP and DNS request graphs below. However, recovery was fairly swift, as the __electric system saw 75% recovery__ by 03:00 local time (08:00 UTC), with full restoration __completed__ at 06:08 local time (11:08 UTC). Traffic volumes began to increase after power was restored.

## Severe weather

### Ireland

__Storm Éowyn__ __wreaked havoc__ on __Ireland__ in late January, knocking out __power and water__, causing property damage, and limiting air and train travel. The storm’s impacts also disrupted Internet connectivity, as __we observed__ traffic from Connacht and Ulster fall by 75% as compared to the previous week at 06:30 local time (06:30 UTC) on January 24. As recovery from the storm progressed over the next several days, Internet traffic gradually recovered as well, with traffic in the two provinces reaching levels near those seen the prior week by mid-day on January 28.

### Réunion

__Cyclone Garance__ made landfall over the French territory of __Réunion__ at ~10:00 local time (06:00 UTC) on February 28. Damage from the storm's 100+ miles/hour (160+ km/hour) winds caused power outages and infrastructure damage, resulting in disruptions to Internet connectivity. The most significant impacts to traffic were observed in the hours after the storm made landfall, but it took __several days before traffic returned to expected levels__, reaching that point around 08:00 local time (04:00 UTC) on March 4.

## Earthquake

### Myanmar

On March 28 at 12:50 local time (06:20 UTC), a __magnitude 7.7 earthquake__ shook __Myanmar__, resulting in __power outages and fuel shortages__. Almost immediately, __traffic dropped by around 40%__ at a country level. __Regionally__, traffic from Nay Pyi Taw dropped 97% as compared to the previous week, Mandalay fell 90%, Ayeyarwady lost 88%, Bago 50%, and Shan State was down 38%.

While recovery efforts stretch into April, regular traffic patterns and volumes bounced back within days, as seen in the HTTP and DNS request graphs below.

However, at a network level, recovery has been mixed. Both __AS134840 (MCCL)__ and __AS136442 (Oceanwave)__ saw significant drops in traffic after the earthquake occurred, and traffic remained disrupted on both networks through the end of the first quarter. Peak traffic on MCCL has increased slightly, but nearly two weeks on, remains significantly lower than pre-earthquake levels. Traffic on Oceanwave saw steady growth after the initial disruption, and as of this writing is approaching pre-earthquake peaks. (It is unclear what caused the significant spike in request traffic seen from Oceanwave on April 3-4.) In contrast to these two providers, traffic from __AS163255 (Mytel)__ saw a significantly smaller disruption, and a __significantly faster recovery__, as did traffic from __AS135300 (Myanmar Broadband Telecom)__.

## Cyberattack

### Russia

On January 7, __Russian__ Internet provider __Nodex (AS29329)__ said in __a post on Russian social media platform VKontakte__ (translated) “*Dear Subscribers, our technical staff is still working on restoring the network. The process is painstaking and long. We express our deep gratitude to those who support us in this difficult moment! This is really important for us. Let me remind you that our network was attacked by Ukrainian hackers, which resulted in its complete failure. At the moment, its functioning is being restored. There will be communication. When, is still unknown.*” The __Ukrainian Cyber Alliance__, a community of pro-Ukraine cyber activists formed in 2016, __claimed responsibility for the attack__ in a Telegram post.

The “complete failure” of the Nodex network is visible in the traffic graph below, where Internet traffic from the network began to drop after 03:00 local time (00:00 UTC) on January 7, reaching zero around 05:30 local time (02:30 UTC). Traffic from the network remained essentially non-existent until around 14:00 local time (11:00 UTC) the next day, recovering fairly quickly after that. Announced IPv4 address space fell by two-thirds at the same time that traffic volume dropped to zero, but recovered at 21:20 local time (18:20 UTC).

## Fire damage

### Los Angeles, California

Between January 7-9, during the early days of the__ 2025 Southern California wildfires__ — which affected the __Palisades__ and __Eaton__ areas in Los Angeles — there were clear Internet disruptions in at least 13 Los Angeles neighborhoods. According to Cloudflare’s data, traffic drops of over 50% compared to the previous week were especially noticeable in cities like Pacific Palisades, Altadena, Malibu, Temple City, and Monrovia, among others. In the weeks that followed, traffic remained significantly lower than before the fires, particularly in Pacific Palisades and Altadena, reflecting the devastation in those areas. However, traffic recovery occurred significantly sooner in Malibu, Temple City, and Monrovia, although peak traffic levels remain somewhat below pre-fire levels. 

### Haiti

On January 15, an __X post__ from the Director General of __Digicel Haiti (AS27653)__ stated (translated) “*Dear customers, last night at 8:30 pm we suffered damage to 2 of our international fiber optic cables caused by a fire in the metropolitan area. At 10:30 am a 3rd outage affected all international services, Internet and Moncash. Our teams are mobilized to resolve the problem as quickly as possible.*” These fires ultimately caused two complete Internet outages for Digicel Haiti’s customers, as seen in the graphs below.

Both traffic and announced IP address space (IPv4 & IPv6) dropped to zero between 20:30 - 21:45 local time on January 14 (01:30 - 02:45 on January 15 UTC) and again between 10:15 - 11:00 local time on January 15 (15:15 - 16:00 UTC).

## Technical problems

### Russia

On January 14, multiple __Russian__ networks, including __AS8359 (MTS)__, __AS12389 (Rostelecom)__, __AS16345 (Beeline)__, __AS31133 (MegaFon)__, and __AS203451 (K-telecom)__ all experienced a brief disruption in connectivity. As the traffic graphs below show, Internet traffic from these networks __dropped by around 80%__ between 14:00 - 14:30 UTC. According to a __statement__ from __Roskomnadzor__,  “*A brief connectivity issue was identified. Network operations were promptly restored.*” However, __industry observers suggested__ that the cause may have been due to an update to the so-called “Russian firewall” that failed and was quickly rolled back.

### Georgia

Subscribers to __Magticom (AS16010)__, one of the largest Internet providers in __Georgia__, experienced a complete outage on January 27. Request traffic and announced IP address space disappeared at 21:25 local time (17:25 UTC), recovering at 01:55 local time on January 28 (21:55 UTC). A (translated) __Facebook post from Magticom__ explained that the company’s Internet connectivity comes through “*channels from Europe*” and that “*damage was reported in Turkey, where heavy snowfall and avalanche risks have prevented the partner company’s technical teams from reaching the affected area*”. Further, it noted that on the backup channel, “*suspicious damage was reported at three points on the Georgian side, in the territory of Adjara…*” Magticom’s published start and end times for the outage align with the loss and recovery of traffic and announced IP address space observed in Cloudflare data. 

### France

Subscribers of __Bouygues Telecom (AS5410)__ in __France__ experienced a brief disruption to their Internet connectivity on March 11. According to a (translated) __X post from the provider__, “*Following a technical incident between 5 a.m. and 7 a.m. you may have encountered difficulties using your services.*” As seen in the request traffic graphs below, a drop in traffic is visible between 05:00 - 06:45 local time (04:00 - 05:45 UTC), aligning with the provider’s stated timeframe. Bouyges Telecom did not provide any subsequent details around the cause of the “technical incident”.

## Unknown cause

### Syria

Major Internet outages and disruptions in __Syria__ are generally well documented, such as the cable cuts discussed above. However, on February 3, a multi-hour disruption was observed in the country, but no underlying cause was ever publicly disclosed. Starting approximately 14:00 local time (11:00 UTC), traffic from the country dropped by approximately 80%, along with a ~60% drop in announced IPv4 address space. Both traffic and announced IP address space returned to expected levels around 23:00 local time (20:00 UTC). The outage was confirmed in an __X post from Syrian Television__.

## Conclusion

While the single government-directed shutdown last quarter, and the lack of such shutdowns this quarter, is an encouraging trend, we expect that it will be short-lived if countries like Iraq and Syria once again take such measures to prevent cheating on nationwide exams. As always, we encourage governments to recognize the collateral damage of such actions, and suggest that they explore alternative solutions to this problem.

The Cloudflare Radar team is constantly monitoring for Internet disruptions, sharing our observations on the __Cloudflare Radar Outage Center__, via social media, and in posts on __blog.cloudflare.com__. Follow us on social media at __@CloudflareRadar__ (X), __noc.social/@cloudflareradar__ (Mastodon), and __radar.cloudflare.com__ (Bluesky), or contact us via __email__.