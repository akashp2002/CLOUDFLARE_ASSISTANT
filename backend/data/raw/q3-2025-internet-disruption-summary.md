---
title: Online outages: Q3 2025 Internet disruption summary
url: https://blog.cloudflare.com/q3-2025-internet-disruption-summary/
date: 2025-10-28
---

# Online outages: Q3 2025 Internet disruption summary

In the third quarter, we observed Internet disruptions with a wide variety of known causes, as well as several with __no definitive or published cause__. Once again, we unfortunately saw a number of __government-directed shutdowns__, including exam-related shutdowns in __Sudan__, __Syria__, and __Iraq__. __Cable cuts__, both submarine and terrestrial, caused Internet outages, including one caused by a __stray bullet__. __A rogue contractor__, among other events, caused power outages that impacted Internet connectivity. Damage from an __earthquake__ and a __fire__ caused service disruptions, as did a targeted __cyberattack__. And a myriad of __technical issues__, including issues with __China’s Great Firewall__, resulted in traffic losses across multiple countries.

As we have noted in the past, this post is intended as a summary overview of observed and confirmed disruptions, and is not an exhaustive or complete list of issues that have occurred during the quarter. A larger list of detected traffic anomalies is available in the __Cloudflare Radar Outage Center__. These anomalies are detected through significant deviations from expected traffic patterns observed across our network. Note that both bytes-based and request-based traffic graphs are used within the post to illustrate the impact of the observed disruptions — the choice of metric to include was generally made based on which better illustrated the impact of the disruption.

## Government-directed shutdowns

### Sudan

Regular drops in traffic from __Sudan__ were observed between 12:00-15:00 UTC (14:00-17:00 local time) each day from July 7-10. Partial outages were observed at __Sudatel (AS15706)__, and near-complete outages at __SDN Mobitel (AS36998)__ and __MTN Sudan (AS36972)__. Similar drops were also seen in traffic to our __1.1.1.1 DNS resolver__ from these impacted __ASNs__.

We have observed Sudan implementing government-directed Internet shutdowns in the past (__2021__, __2022__), and given that the timing aligns with the last four days of __postponed 2024 secondary school certificate examinations__, in addition to fitting the pattern of short-duration disruptions repeating across multiple days, we believe that these drops in traffic were exam-related shutdowns as well. 

### Syria

In our __second quarter post__, we covered the cellular connectivity-focused exam-related Internet shutdowns that __Syria__ chose to implement this year in an effort to limit their impact. During the second quarter, the shutdowns associated with the “Basic Education Certificate” took place on June 21, 24, and 29 between 05:15 - 06:00 UTC (08:15 - 09:00 local time). Exams and associated shutdowns for the “Secondary Education Certificate” were scheduled to take place between July 12 and August 3, and during that period, we observed six additional Internet disruptions in Syria on July 12, 17, 21, 28, 31, and August 3, as shown in the graph below.

At the end of the exam period, the __Syrian Ministry of Education posted a Telegram message__ that was presumably intended to justify the shutdowns, and the focus on cellular connectivity. Translated, it said in part:

“*As part of its efforts to ensure the integrity of the examination process, and in coordination with relevant authorities, the Ministry of Education was able to uncover organized exam cheating networks in three examination centers in Lattakia Governorate. These networks used advanced electronic technologies and devices in their attempt to manipulate the exam process.*

*The network was seized in cooperation with the Lattakia Education Directorate, following close monitoring and detection of suspicious attempts. It was found that members of the network used small earphones, wireless communication devices, and mobile phones equipped with advanced transmission and reception technologies, which contradict educational values and violate the integrity of the examination process and the principle of justice.*”

### Venezuela

A slightly more unusual government directed shutdown took place in __Venezuela__ on August 18 when Venezuelan provider __SuperCable (AS22313)__ ceased service. An __X post__ from Venezuelan industry watcher __VE sin Filtro__ published a notification from __CONATEL, the National Commission of Telecommunications in Venezuela__, that notified SuperCable that as of March 14, 2025, its authority to operate in the country had been revoked, and established a 60 day transition period so that users could find another provider. Another __X post from VE sin Filtro__ shared an email that SuperCable subscribers received from the company announcing the end of the service and, and noted that half an hour after the email was sent, subscribers were left without Internet connectivity. Traffic began to fall at 15:00 UTC (11:00 local time), and was gone after 15:30 UTC (11:30 local time). Connectivity remained shut down through the end of the quarter.

Interestingly, we did not see a corresponding full loss of announced IP address space when traffic disappeared. However, such full losses did occur between __August 19-21__, and again briefly on __September 16__. The number of announced /24s (blocks of 256 IPv4 addresses) fell from 95 to 63 on __September 25__, and remained at that level through the end of the quarter.

### Iraq

Similar to Syria, we covered the latest rounds of exam-related Internet shutdowns in __Iraq__ in our __second quarter blog post__. In that post, we noted that the shutdowns in the main part of the country ran until July 3 for __preparatory school exams__, and through July 6 in the Kurdistan region. These can be seen in the graph below.

The __Kurdistan Regional Government in Iraq ordered Internet services to be suspended__ on August 23 between 03:30 and 04:45 UTC (6:30-7:45 local time), and again every Saturday, Monday, and Wednesday until September 8 to prevent cheating on the __second round of grade 12 exams__. Similar to last quarter, __KNET (AS206206)__, __Newroz Telecom (AS21277)__, __IQ Online (AS48492)__, and __KorekTel (AS59625)__ were impacted by the ordered shutdowns.

In the main part of the country, starting on August 26, the latest round of __Internet shutdowns for high school exams__ began, scheduled through September 13, taking place between 03:00-05:00 UTC (06:00-08:00 local time). Networks impacted by these shutdowns included __Earthlink (AS199739)__, __Asiacell (AS51684)__, __Zainas (AS59588)__, __Halasat (AS58322)__, and __HulumTele (AS203214)__.

### Afghanistan

In mid-September, the Taliban __ordered the shutdown of fiber optic Internet connectivity__ in multiple provinces across __Afghanistan__, as part of a drive to “prevent immorality”. It was the first such ban issued since the Taliban took full control of the country in August 2021. As many as __15 provinces__ experienced shutdowns, and these regional shutdowns __blocked__ Afghani students from attending online classes, __impacted__ commerce and banking, and __limited access__ to government agencies and institutions such as passport and registration offices, customs offices.

Less than two weeks later, just after 11:30 UTC (16:00 local time) on Monday, September 29, 2025, subscribers of wired Internet providers in __Afghanistan__ experienced a __brief service interruption__, lasting until just before 12:00 UTC (16:30 local time). Mobile providers __Afghan Wireless (AS38472) and Etisalat (AS131284)__ remained available during that period. However, just after 12:30 UTC (17:00 local time), the Internet was __completely shut down__, taking the country completely offline.

These shutdowns are reviewed in more detail in our September 30 blog post, * Nationwide Internet shutdown in Afghanistan extends localized disruptions*. Connectivity was restored around 11:45 UTC (16:15 local time) on October 1.

## Fiber optic cable damage

### Dominican Republic

On July 7, a __post on X from Claro__ alerted subscribers to a service disruption caused by damage to two fiber optic cables. According to a __subsequent post__, one was damaged by work being done by __CORAAVEGA__ (La Vega Water And Sewerage Corporation) and the other by work being done by the Dominican Electric Transmission Company. As a result of the damage, traffic from __Claro (AS6400)__ began to drop just before 16:00 UTC (12:00 local time), falling just over two-thirds compared to the prior week. Claro’s technicians were able to quickly locate the faults and repair them, with traffic recovering around 18:00 UTC (14:00 local time).

### Angola

Between 12:45-15:45 UTC (13:45-16:45 local time) on July 19, users in __Angola__ experienced an Internet disruption, with __Unitel Angola (AS37119)__ experiencing __as much as a 95% drop in traffic__ as compared to the previous week, and __Connectis (AS327932)__ suffering a complete outage. According to an __X post from Unitel Angola__, it “*was caused by a disruption at our partner Angola Cables, resulting from public road works that affected the national fiber optic interconnections.*”

However, the timing of the disruption coincided with protests over the rise in diesel fuel prices, and local non-governmental organizations __disputed__ Unitel Angola’s explanation, __claiming__ that it was actually due to a government-directed Internet shutdown. Multiple Angolan network providers experienced a drop in announced IP address space during the period the Internet disruption occurred, and analysis of routing information for these networks finds that they share __Angola Cables (AS37468)__ as an upstream provider, lending some credence to the explanation from Unitel Angola.

### Haiti

__Digicel Haiti (AS27653)__ is no stranger to Internet disruptions caused by damage to both terrestrial and submarine cables, experiencing such problems during the __first__ and __second__ quarters of 2025, as well as __first__, __second__, and __third__ quarters of 2024. The most recent such disruption occurred on August 26, when they experienced two different cuts on their fiber optic infrastructure, __according to an X post__ from the company’s Director General. Traffic __dropped by approximately 80%__ during the disruption, which lasted from 19:30-23:00 UTC (15:30-19:00 UTC).

### Pakistan & United Arab Emirates

Telegeography’s __Submarine Cable Map__ shows that the Red Sea has a high density of submarine cables that carry data between Europe, Africa, and Asia. Cuts to these cables __can significantly impact connectivity__, ranging from increased latency on international connections to complete outages. The impacts may only affect a single country, or they may disrupt multiple countries connected to a damaged cable. On September 6, __Pakistan Telecom (AS17557)__ __posted a message on X__ that stated “*We would like to inform that submarine cable cuts have occurred in Saudi waters near Jeddah, impacting partial bandwidth capacity on  SMW4 and IMEWE systems. As a result, internet users in Pakistan may experience some service degradation during peak hours.*” (Initial reporting that the cable cuts occurred near Jeddah were apparently incorrect, as the 

__damage occurred in Yemeni waters__.)

Looking at the impact in Pakistan, we observed traffic drop by 25-30% in Sindh and Punjab between 12:00-20:00 UTC (17:00 - 01:00 local time).

In the __United Arab Emirates__, Etisalat alerted customers via __a post on X__ that they “*may experience slowness in data services due to an interruption in the international submarine cables.*” Between 11:00-22:00 UTC (15:00-02:00 local time) on September 6, traffic from __AS8966 (Etisalat)__ __dropped as much as 28%__.

Also in the UAE, service provider __du (AS15802)__ told their customers via a post on X that “*You may experience some slowness in our data services due to an International submarine cable cut.*” This slowness is visible in Radar’s Internet quality metrics for the network between 11:00-22:00 UTC (15:00-02:00 local time) on September 6, with __median bandwidth__ dropping by more than half, from 25 Mbps to as low as 9.8 Mbps, and __median latency__ doubling from 30 ms to over 60 ms.

The graphs below provide __another view of the impact__ of the cable cuts, based on Cloudflare network probes between New Delhi (del-c) to London (lhr-a) and Bombay (bom-c) to Frankfurt (fra-a). For the former pair of data centers, mean latency grew by approximately 20%, and for the latter pair, by approximately 30%, starting around 23:00 UTC on September 5. (The stable latency line at the bottom of both graphs represents probes going over the Cloudflare backbone, which was not impacted by the cable cuts.)

### Texas, United States

Fiber optic cables are frequently damaged by errant ship anchors (submarine) or construction equipment (terrestrial), but on September 26, __a stray bullet damaged a cable__ in the Dallas, Texas area, disrupting Internet connectivity for __Spectrum (AS11427)__ customers. Spectrum __acknowledged the service interruption__ in a post on X, followed by __another post__ four and a half hours later stating that the issue had been resolved. Although neither post cited the bullet as the cause of the disruption, __news reports__ attributed the claim to a Spectrum spokesperson. Overall, the disruption was fairly nominal, lasting for just two hours between 18:00-20:00 UTC (13:00-15:00 local time), with traffic dropping less than 25% as compared to the prior week.

### South Africa

“Major cable breaks” disrupted Internet connectivity for customers of __Telkom (AS37457)__ in __South Africa__ on September 27. Although Telkom acknowledged the __initial service disruption__ and its __subsequent resolution__ in posts on X, it didn’t provide any information about the cause in these posts. However, it apparently later __issued a statement__, stating “*Telkom confirms that mobile voice and data services, which were disrupted earlier on Saturday due to major cable breaks, have now been fully restored nationwide.*” The disruption lasted six hours, from 08:00-14:00 UTC (10:00-16:00 local time), with traffic dropping as much as 50% as compared to the previous week.

## Power outages cause Internet disruptions

### Tanzania

A reported __power outage at one of Airtel Tanzania's data centers__ on July 1 resulted in a multi-hour disruption in connectivity for its mobile customers. The service interruption occurred between 11:30-18:00 UTC (14:30-21:00 local time), with traffic dropping on __Airtel Tanzania (AS37133)__ by as much as 40% as compared to the previous week.

### Czech Republic

According to the Industry and Trade Ministry in the __Czech Republic__, __a fallen power cable caused a widespread power outage__ on July 4. This power outage impacted Internet connectivity within the country, with __traffic dropping__ by as much as 32%. Traffic fell just after the power outage began at 10:00 UTC (12:00 local time), and although it was __“nearly fully resolved”__ by 16:00 UTC (18:00 local time), traffic did not return to expected levels until closer to 20:00 UTC (22:00 local time). This trailing traffic recovery aligns with a __published report__ that noted “*While ČEPS, the national transmission system operator, restored full grid functionality by mid-afternoon, tens of thousands remained without electricity into the evening.*”

### St. Vincent and the Grenadines

On __St. Vincent and the Grenadines__, the St Vincent Electricity Services Limited (VINLEC) __stated in a Facebook post__ that a “system failure” caused a power outage that affected customers on mainland St. Vincent. According to __VINLEC__, the system failed at approximately 11:30 local time on August 16 (03:30 UTC on August 17), and power was restored to all customers just after 04:00 local time on August 17 (08:00 UTC). During the four-hour power outage, which also disrupted Internet connectivity, traffic dropped by as much as 80% below expected levels.

### Curaçao

In __Curaçao__, a series of Facebook posts from __Aqualectra__, the island’s water and power company, __confirmed__ that there was a power outage, and provided updates on the __progress__ towards __restoration__. The impact of the power outage to Internet connectivity was visible in traffic disruptions across several Internet service providers, including __Flow (AS52233)__ and __UTS (AS11081)__. The observed disruptions lasted for most of the day, with traffic dropping around 06:45 UTC (02:45 local time) and recovering to expected levels around 23:45 UTC (19:45 local time). During the disruption, __the country's traffic dropped by over 80%__ as compared to the previous week, with Flow experiencing a near complete outage.

### Cuba

Wide-scale power outages occur all too frequently in __Cuba__, and when power is lost, Internet connectivity follows. We have __covered many such events in this series of blog posts__ over the last several years, and the latest occurred on September 10. That morning, __an X post__ from the __Unión Eléctrica de Cuba__ reported the collapse of the national electric power system at 09:14 local time (13:14 UTC) following the unexpected shutdown of the __Antonio Guiteras Thermoelectric Power Plant (CTE)__. The island’s Internet traffic dropped by nearly 60% (as compared to expected levels) almost immediately, and remained lower than normal for over a day, returning to expected levels around 17:15 UTC on September 11 (13:15 local time) when the Ministerio de Energía y Minas de Cuba __posted on X__ that the national electric system had been restored.

### Gibraltar

A contractor cutting through three high voltage cables caused a nationwide power outage in __Gibraltar__ on September 16, according to a __Facebook post from the Gibraltar government__. This power outage resulted in a disruption to Internet traffic between 11:15-18:30 UTC (13:15-20:30 local time), __falling as low as 80%__ below the previous week.

## Earthquake

### Kamchatka Peninsula, Russia

A __magnitude 8.8 earthquake__ struck the __Kamchatka Peninsula__ in __Russia__ at 23:24 UTC on July 29 (11:24 local time on July 30), and was powerful enough to trigger __tsunami warnings__ for __Japan__, __Alaska__, __Hawaii__, __Guam__, and other Russian regions. The graphs below show that there was an immediate impact to Internet traffic across several networks in the region, including __Rostelecom (AS12389)__ and __InterkamService (AS42742)__, where traffic dropped by 75% or more. While traffic started to recover almost immediately across both providers, traffic on Rostelecom approached expected levels much more quickly than on InterkamService.

## Targeted cyberattack

### Yemen

A __cyberattack targeting Houthi-controlled YemenNet__ __(AS30873)__ on August 11 briefly disrupted connectivity across the network in __Yemen__. A significant drop in traffic occurred at around 14:15 UTC (17:15 local time), recovering by 15:00 UTC (18:00 local time). This observed drop in traffic aligns with the reported timing and duration of the attack, which was focused on YemenNet’s ADSL infrastructure.

The attack also apparently impacted YemenNet’s routing, as announced IPv4 address space began to decline as the attack commenced. Although the attack ended within an hour after it started, announced address space remained depressed for approximately an additional hour, reaching as low as 510 /24s (blocks of 256 IPv4 addresses) being announced, down from a “steady state” of 870 /24s.

## Fire causes infrastructure damage

### Egypt

A __fire at the Ramses Central Exchange in Cairo, Egypt__ on July 7 disrupted telecommunications services for a number of providers with infrastructure in the facility. The fire broke out in a Telecom Egypt equipment room, and impacted connectivity across multiple providers, including __Etisalat (AS36992)__, __Mobinil (AS37069)__, __Orange Egypt (AS24863)__, and __Vodafone Egypt (AS24835)__. Internet traffic across these providers initially dropped at 14:30 UTC (17:30 local time). Recovery to expected levels varied across the providers, with Etisalat recovering by July 9, Vodafone and Mobinil by July 10, and Orange Egypt on July 11.

On July 10, Telecom Egypt __announced__ that services affected by the fire had been restored, after operations were transferred to alternative exchanges.

## Technical problems

### Starlink

Global satellite Internet service provider __Starlink (AS14593)__ acknowledged a July 24 network outage through a __post on X__. The Vice President of Network Engineering at SpaceX explained, in a __subsequent X post__, that “*The outage was due to failure of key internal software services that operate the core network.*”

Traffic initially dropped around 19:15 UTC, and the disruption lasted approximately 2.5 hours. The impact of the Starlink outage was particularly noticeable in countries including __Yemen and Sudan__, where traffic dropped by approximately 50%, as well as in __Zimbabwe, South Sudan, and Chad__.

### China

At around 16:30 UTC on August 19 (00:30 local time on August 20), we observed an anomalous 25% drop in __China’s__ Internet traffic. Our analysis of related metrics found that this disruption caused a drop in the share of IPv4 traffic, as well as a spike in the share of HTTP traffic (meaning that HTTPS traffic share had fallen), as shown in the graphs below.

Further analysis also found the share of __TCP connections terminated in the Post SYN stage__ doubled during the observed outage, from 39% to 78%, as shown below. The cause of these unusual observations was ultimately uncovered by a __Great Firewall Report blog post__, which stated, in part: “*Between approximately 00:34 and 01:48 (Beijing Time, UTC+8) on August 20, 2025, the Great Firewall of China (GFW) exhibited anomalous behavior by unconditionally injecting forged TCP RST+ACK packets to disrupt all connections on TCP port 443. This incident caused massive disruption of the Internet connections between China and the rest of the world. … The responsible device does not match the fingerprints of any known GFW devices, suggesting that  the incident was caused by either a new GFW device or a known device operating in a novel or misconfigured state.*” This explanation is consistent with the anomalies visible in the Radar graphs.

### Pakistan

Subscribers of __Nayatel (AS23674)__ experienced an approximately 90 minute disruption to Internet connectivity on September 24, due to a __reported outage at an upstream provider__. Traffic dropped as much as 57% between around 09:15-10:45 UTC (14:15-15:45 local). __Transworld (AS38193)__ is one of several __upstream providers__ to Nayatel, and a more significant drop in traffic is visible for that network, lasting from around 09:15-12:15 UTC (14:15-17:15 local time). The Nayatel disruption was likely less significant than the one seen at Transworld because Transworld is upstream of only a portion of the prefixes originated by Nayatel — traffic from other Nayatel prefixes was carried by other providers that remained available.

## No definitive cause

### Iran

Several weeks after experiencing a __full Internet shutdown__, __Iran__ again experienced a sudden drop in Internet traffic around 21:00 UTC on July 5 (00:30 local time on July 6), with __traffic falling 80%__ as compared to the prior week. While most of the “unknown” disruptions covered in this series of posts are observed but have no associated acknowledgement or explanation, this disruption had multiple competing explanations.

A __published report__ noted “*IRNA, Iran’s official news agency, cited the state-run Telecommunications Infrastructure Company, reporting a national-level disruption in international connectivity that affected most internet service providers Saturday night. Yet government officials have not publicly addressed the cause.*” However, posts from civil society groups that follow Internet connectivity in Iran (__net4people__, __FilterWatch__) suggested that the disruption was again due to an intentional shutdown. And a __post thread on X__ referenced, and disputed, a claim that the disruption was due to a DDoS attack. Unfortunately, no definitive root cause for this disruption could be found.

### Colombia

Customers of Claro Colombia experienced an Internet disruption that lasted just over 30 minutes on August 6, with __traffic falling two-thirds or more__ as compared to the prior week between 16:45 - 17:20 UTC. The disruption affected multiple ASNs owned by Claro, including __AS10620__, __AS14080__, and __AS26611__. (The Telmex Colombia and Comcel names shown in the graphs below are historical – Telmex and Comcel __merged in 2012__ and have operated under the Claro brand since then.) Claro did not acknowledge the disruption on social media, nor did it provide any explanation for it.

### Pakistan

A near-complete outage at __Pakistani__ backbone provider __PTCL (AS17557)__ caused traffic from the network provider to drop 90% at 16:10 UTC (21:10 local time) on August 19. PTCL acknowledged the issue in a __post on X__, noting “*We are currently facing data connectivity challenges on our PTCL and Ufone services.*” Although they __published a subsequent post__ several hours later after service was restored, they did not provide any additional information about the cause of the outage. However, __one published report__ claimed “*The disruption was primarily caused by a technical fault in PTCL’s fiber optic infrastructure.*” while __another report__ claimed “*According to industry sources, the internet disruption in Pakistan may be connected to a technical fault in the fiber optic backbone or issues with main internet providers responsible for international online traffic.*

Interestingly, __traffic from PTCL to Cloudflare’s 1.1.1.1 DNS resolver__ spiked as the outage began, and the __share of requests made over UDP__ grew from 94% to 99%. In addition, __routing data__ shows that there was also a small drop in announced IPv4 address space coincident with the outage. However, these additional observations do not necessarily confirm a “technical fault in PTCL’s fiber optic infrastructure” as the ultimate cause of the disruption.

### South Africa

To their credit, __South African__ provider __RSAWEB (AS37053)__ __quickly acknowledged an issue__ with their FTTx and Enterprise connectivity on September 10, but neither their initial post nor subsequent updates provided any information on the cause of the problem. Whatever the cause, it resulted in a near-complete loss of Internet traffic from RSAWEB between 15:00 and 16:30 UTC (17:00 - 18:30 local time).

Routing data also shows a loss of just two announced /24 address blocks concurrent with the outage, dropping from 470 to 468. Unless all of RSAWEB’s outbound traffic was flowing through this limited amount of IP address space, it seems unusual that the withdrawal of just 512 IPv4 addresses from the=e routing table would have such a significant impact on the network’s traffic.

### SpaceX Starlink

After experiencing a __brief disruption in July__ due to a software failure, __Starlink (AS14593)__ suffered another short disruption between 04:00-05:00 UTC on September 15. Although Starlink generally acknowledges disruptions to their global network on __their X account__, and often providing a root cause, in this case they __apparently published an acknowledgement__ on X, but deleted it after the issue was resolved. In addition to the drop in traffic, we observed a concurrent drop in announced IPv4 address space and spike in BGP announcements (likely withdrawals), suggesting that the disruption may have been caused by a network-related issue.

## Conclusion

The recent __launch of regional traffic insights__ on Radar brings yet another perspective to our ability to investigate observed Internet traffic anomalies. We can now drill down at regional and network levels, as well as exploring the impact across DNS traffic, connection bandwidth and latency, TCP connection tampering, and announced IP address space, helping us understand the impact of such events. And while these blog posts feature graphs from __Radar__ and the __Radar Data Explorer__, the underlying data is available from our __rich API__. You can use the API to retrieve data to do your own local monitoring or analysis, or the __Radar MCP server__ to incorporate Radar data into your AI tools.

The Cloudflare Radar team is constantly monitoring for Internet disruptions, sharing our observations on the __Cloudflare Radar Outage Center__, via social media, and in posts on __blog.cloudflare.com__. Follow us on social media at __@CloudflareRadar__ (X), __noc.social/@cloudflareradar__ (Mastodon), and __radar.cloudflare.com__ (Bluesky), or contact us via __email__.