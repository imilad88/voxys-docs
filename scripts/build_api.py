#!/usr/bin/env python3
"""Builds the API reference from the app's own API document (swagger/full.json, made by `rake voxys:openapi:build`).

    python3 scripts/build_api.py ../wt-047-mega570/swagger/full.json

Writes one file per area to api-reference/ and the "API Reference" part of docs.json. Endpoints of features that are
not public yet, of the operator, or that only our own screens use are left out (HIDDEN).
"""
import copy, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
METHODS = ('get', 'post', 'put', 'patch', 'delete')
SERVER = 'https://connect.voxys.ai'

# file -> (group, description, {tag in the app: name shown})
AREAS = {
    'application': ('Conversations and team', 'Accounts, inboxes, contacts, conversations, messages, agents and settings', [
        'Account', 'Agents', 'Teams', 'Two-step Login', 'Inboxes', 'Contacts', 'Contact Labels', 'Conversations', 'Conversation',
        'Conversation Assignments', 'Labels', 'Messages', 'Canned Responses', 'Automation Rule', 'Account AgentBots', 'Custom Attributes',
        'Custom Filters', 'Help Center', 'Integrations', 'Webhooks', 'Profile', 'Api Keys', 'Audit Logs', 'Saml Settings', 'Translations',
        'Panel Layouts', 'Whatsapp Connection Statuses', 'Integrations Hooks']),
    'client': ('Website and app chat', 'Public endpoints for building your own chat window', ['Inbox API', 'Contacts API', 'Conversations API', 'Messages API', 'CSAT Survey Page']),
    'voxys_messaging': ('Sending messages', 'One endpoint to message customers on any channel, scheduled and proactive messages', [
        'Outbound Messages', 'Scheduled Messages', 'Proactive Messaging', 'Consent Events', 'Compliance Settings', 'Documents']),
    'voxys_whatsapp': ('WhatsApp', 'Message templates and WhatsApp Flows', ['WhatsApp Templates', 'Whatsapp Templates', 'WhatsApp Flows', 'Whatsapp Flows']),
    'voxys_campaigns': ('Campaigns', 'Campaigns, audiences, scheduling and results', [
        'Campaigns', 'Campaigns Extended', 'Campaign Contact Lists', 'Campaign Audience', 'Campaign Scheduler', 'Campaign Analytics', 'Outbound Reports']),
    'voxys_crm': ('CRM', 'Leads, companies, pipelines, deals and activities', [
        'Leads', 'Leads Assignment Rules', 'Companies', 'Pipelines', 'Funnels Cards', 'Funnels Stage Rules', 'Item Templates', 'Funnels Card Imports',
        'Funnels Bulk Messages', 'Funnels Analytics', 'Follow-up Tasks', 'Follow Up Tasks', 'Activity Types', 'Conversation CRM', 'Crm Bulk Operations']),
    'voxys_apps': ('Apps', 'Your own apps: definitions, records, screens, automations and booking pages', ['Apps']),
    'voxys_appointments': ('Appointments', 'Services, providers, schedules, bookings and reminders', [
        'Appointments', 'Appointment Services', 'Providers', 'Provider Schedules', 'Provider Blocks', 'Booking Resources', 'Appointment Reminders',
        'Appointment Documents', 'Appointment Sync Providers', 'Calendar', 'Calendar Connections']),
    'voxys_projects': ('Projects', 'Projects, tasks, milestones and discussions', [
        'Projects', 'Projects Tasks', 'Projects Milestones', 'Projects Discussions', 'Projects Members', 'Projects Conversations', 'Projects Activities', 'Project Templates']),
    'voxys_team_chat': ('Team chat', 'Channels and messages between colleagues', ['Internal Channels', 'Internal Channel Categories', 'Internal Chat']),
    'voxys_flows': ('Bot flows', 'Build, test and publish conversation flows', ['Chatbot Flows']),
    'voxys_ai': ('AI', 'Captain AI, the team assistant, Customer Pulse and AI usage', [
        'Captain Memories', 'Captain Reply Helpers', 'Captain Classifications', 'Captain Task States', 'Captain Customer Tools', 'Captain Tool Approvals',
        'Captain Tool Policies', 'Captain Runtime Settings', 'Captain Runtime Metrics', 'Captain Golden Cases', 'Operator Assistant', 'Ai Apps', 'Customer Pulse', 'AI Usage']),
    'voxys_commerce': ('Catalog, stores and orders', 'Products, connected stores, checkout and orders', [
        'Catalogs', 'Catalog & Products', 'Menu Modifier Groups', 'Store Connectors', 'Commerce Checkout', 'Commerce Orders', 'Orders', 'Account Money',
        'Integrations Merchant Payments', 'Integrations Delivery Providers', 'Integrations Salla', 'Integrations Zid', 'Integrations Woocommerce',
        'Integrations Magento', 'Integrations Demandware', 'Integrations Foodics']),
    'voxys_connectors': ('Business systems', 'Odoo, CRM systems, clinics, laundries and call centres', [
        'Odoo CRM', 'Integrations Crm Sync', 'FHIR Healthcare', 'Integrations Snapos', 'Integrations Five9', 'Integrations Five9 Agent']),
    'voxys_voice': ('Calls and phone system', 'Phone lines, menus, queues, calls and call reports', ['Calls', 'Sip Trunks', 'Voice Engine', 'Call Reports']),
    'voxys_reports': ('Reports', 'Conversation, sales and activity reports, and your own dashboards', [
        'Reports', 'Summary Reports', 'Report Dashboards', 'Report Widgets', 'Report Visibilities', 'Leads Reports', 'Lead Quality Reports', 'Companies Reports',
        'Activities Reports', 'Meetings Reports', 'Attribution Reports']),
    'voxys_developer': ('Developer account', 'Your developer plan, wallet and client connect links', ['Developer']),
    'voxys_billing': ('Billing', 'Plan, invoices and payment methods of the account', [
        'Billings', 'Billing Summaries', 'Billing Catalogs', 'Billing Quotes', 'Billing Checkouts', 'Billing Invoices', 'Billing Payment Methods',
        'Billing Profiles', 'Billing Subscriptions', 'Payment Proofs']),
    'voxys_brand': ('Your own brand', 'Brand, domains and e-mail sender of a white-label workspace', ['White Label', 'Business Identities']),
    'voxys_platform': ('Platform', 'Create accounts and users from your own system. Needs a platform token from us', ['Accounts', 'Account Users', 'AgentBots', 'Users']),
}
HIDDEN = {
    # not public yet
    'Captain Phone Calls', 'Voice Ai', 'Captain Meta Projections', 'Integrations Google Sheets', 'Integrations Tiktok Ads', 'Meta Ads Settings',
    'Meta Conversion Events', 'Meta Lead Forms', 'Platform Reseller', 'Billing Referrals', 'Membership Settings',
    # the operator's
    'Platform AI Credits', 'Billing Accounts', 'Billing Catalog', 'Voxys Hub Bindings', 'Voxys Hub Connect Sessions', 'Voxys Hub Status',
    # only our own screens
    'Platform Banners', 'Dashboard Scripts', 'Push Actions', 'Oauth', 'Onboarding Flows',
}
HIDDEN_PATHS = re.compile(r'whatsapp_topup|topup|set_voice_ai|voice_ai|facebook_comment|comment_moderation|/debug|panel_layout/reset_all')
NAMES = {
    'Account AgentBots': 'Agent bots', 'AgentBots': 'Platform agent bots', 'Automation Rule': 'Automation rules', 'Conversation': 'Conversations', 'Api Keys': 'API keys',
    'Saml Settings': 'Single sign-on', 'Panel Layouts': 'Conversation side panel', 'Whatsapp Connection Statuses': 'WhatsApp connection', 'Integrations Hooks': 'Integrations',
    'Whatsapp Templates': 'WhatsApp templates', 'WhatsApp Templates': 'WhatsApp templates', 'Whatsapp Flows': 'WhatsApp Flows', 'Consent Events': 'Do not contact list',
    'Compliance Settings': 'Stop words', 'Campaigns Extended': 'Contact lists', 'Campaign Contact Lists': 'Contact lists', 'Campaign Audience': 'Campaign audience',
    'Campaign Scheduler': 'Campaign schedule', 'Campaign Analytics': 'Campaign results', 'Outbound Reports': 'Outbound reports', 'Outbound Messages': 'Outbound messages',
    'Leads Assignment Rules': 'Lead assignment rules', 'Funnels Cards': 'Deals', 'Funnels Stage Rules': 'Stage rules', 'Item Templates': 'Pipeline item templates',
    'Funnels Card Imports': 'Deal imports', 'Funnels Bulk Messages': 'Pipeline messages', 'Funnels Analytics': 'Pipeline analytics', 'Follow-up Tasks': 'Activities',
    'Follow Up Tasks': 'Activities', 'Crm Bulk Operations': 'Bulk operations', 'Projects Tasks': 'Project tasks', 'Projects Milestones': 'Project milestones',
    'Projects Discussions': 'Project discussions', 'Projects Members': 'Project members', 'Projects Conversations': 'Project conversations', 'Projects Activities': 'Project activity',
    'Internal Channels': 'Channels', 'Internal Channel Categories': 'Channel categories', 'Internal Chat': 'Links in team chat', 'Chatbot Flows': 'Bot flows',
    'Captain Memories': 'Customer facts', 'Captain Reply Helpers': 'Reply helpers', 'Captain Classifications': 'Label suggestions', 'Captain Task States': 'Conversation memory',
    'Captain Customer Tools': 'Actions for customers', 'Captain Tool Approvals': 'Action approvals', 'Captain Tool Policies': 'Action rules',
    'Captain Runtime Settings': 'Assistant settings', 'Captain Runtime Metrics': 'Assistant health', 'Captain Golden Cases': 'Test questions', 'Operator Assistant': 'Team assistant',
    'Ai Apps': 'Connected AI apps', 'AI Usage': 'AI usage', 'Catalog & Products': 'Products', 'Menu Modifier Groups': 'Menu options', 'Store Connectors': 'Store connections',
    'Commerce Checkout': 'Checkout settings', 'Commerce Orders': 'Orders', 'Account Money': 'Currency and payment methods', 'Integrations Merchant Payments': 'Payment companies',
    'Integrations Delivery Providers': 'Delivery companies', 'Integrations Salla': 'Store connections', 'Integrations Zid': 'Store connections',
    'Integrations Woocommerce': 'Store connections', 'Integrations Magento': 'Store connections', 'Integrations Demandware': 'Store connections', 'Integrations Foodics': 'Store connections',
    'Odoo CRM': 'Odoo', 'Integrations Crm Sync': 'CRM systems', 'FHIR Healthcare': 'Clinics (FHIR)', 'Integrations Snapos': 'SnapOS', 'Integrations Five9': 'Five9',
    'Integrations Five9 Agent': 'Five9 agent', 'Sip Trunks': 'Phone lines (SIP)', 'Voice Engine': 'Phone system', 'Call Reports': 'Call reports', 'Report Visibilities': 'Who sees reports',
    'Billings': 'Plan and usage', 'Billing Summaries': 'Plan and usage', 'Billing Catalogs': 'Plans and prices', 'Billing Quotes': 'Plans and prices', 'Billing Checkouts': 'Checkout',
    'Billing Invoices': 'Invoices', 'Billing Payment Methods': 'Payment methods', 'Billing Profiles': 'Billing details', 'Billing Subscriptions': 'Subscription',
    'White Label': 'Brand and domains', 'Business Identities': 'Business details', 'Developer': 'Developer plan and wallet',
}


def shown(tag):
    return NAMES.get(tag, tag)


def app_tag(path):
    part = path.split('/apps/', 1)[1] if '/apps/' in path else ''
    for rx, name in ((r'^definitions', 'App definitions'), (r'/delivery/', 'Orders and delivery'), (r'/showcase/', 'Property listings'),
                     (r'/(rounds|people)', 'Team rounds'), (r'/(quiet_customers|inactive_contacts)', 'Quiet customers'), (r'record|bulk|import|export|photo|file|kanban|calendar|planner|timeline', 'App records'), (r'template|install|marketplace|listing', 'Ready apps'),
                     (r'automation|action|rule|button|reminder|webhook', 'App automations'), (r'booking|public_page|page', 'Booking and public pages'),
                     (r'report|chart|insight|stats|today|dashboard', 'App reports and Today'), (r'sync|connect|source', 'App data sync'),
                     (r'builder|draft|approval|version|ai|proposal', 'App builder'), (r'document|pdf', 'App documents')):
        if re.search(rx, part):
            return name
    return 'Apps'


# Notes to ourselves in the app's document: said the way a developer outside needs it, or left out.
REWORD = [
    (r'using a platform app token from \*\*Super Admin\*\*', 'using the platform token you get from us'),
    (r'Create a platform app in \*\*Super Admin\*\* to get its token\.', 'The platform token you get from us.'),
    (r' \(or not a super admin, where required\)', ''), (r' ?\(contract §\d+\)', ''), (r'\n?[^\n.]*[Ll]egacy billing engine[^\n.]*(\.|$)', ''),
    (r'(Requires an account administrator) and an account on the billing v2 engine \(legacy accounts get 409 `billing_engine_legacy`\)', r'\1'),
    (r'Set by the platform operator when', 'Set when'), (r'for the platform operator to review', 'for us to review'), (r'; approval happens in Super Admin', ''),
    (r'hidden by the platform operator', 'switched off'), (r'(else the|the|The) installation( colour| brand|\'s asset)', lambda m: f'{m[1]} Voxys{m[2]}'),
    (r'`CAPTAIN_GOLDEN_MANUAL_RUNS_PER_HOUR` runs an hour \(default 6\)', '6 runs an hour'), (r'`OUTBOUND_API_IDEMPOTENCY_TTL_HOURS`\s*\(default 7 days\)', '7 days'),
    (r' \(installation setting\)', ''), (r' (is enabled|can be connected)? ?on (this|the) installation', r' \1'), (r'this installation can connect', 'you can connect'),
    (r' and SAML SSO enabled \.', '.'), (r'ERPNext could', 'We could'), (r'\(WhiteLabel::Brand\) ', ''), (r'Captain::Assistant', 'Captain AI'), (r'a voice the operator made', 'one of our own voices'),
    (r'set by the operator', 'set by us'), (r'configurable by the installation', 'can be changed for you'),
]


def clean(node):
    """Our own name and address everywhere, except header, event and field names a developer has to type."""
    if isinstance(node, dict):
        return {key: clean(value) for key, value in node.items() if not str(key).startswith('x-')}
    if isinstance(node, list):
        return [clean(value) for value in node]
    if not isinstance(node, str):
        return node
    for pattern, new in REWORD:
        node = re.sub(pattern, new, node)
    if 'hatwoot' not in node:
        return node
    text = re.sub(r"Available in Chatwoot `v[\d.]+` and later\.?", '', node)
    text = re.sub(r'\s*For new integrations, use Bearer authentication in Chatwoot[^.]*(\.\d+)*[^.]*\.', '', text)
    text = re.sub(r'\n*\s*Learn more about source_id: \S+', '', text)
    text = text.replace('https://app.chatwoot.com', SERVER).replace('https://www.chatwoot.com', 'https://www.example.com').replace('chatwoot.help', 'help.example.com')
    text = re.sub(r'(?<![\w-])(www\.)?chatwoot\.com', 'example.com', text)
    text = re.sub(r', the Chatwoot API plus every Voxys feature endpoint', '', text)
    return re.sub(r'(?<![\w$.-])[Cc]hatwoot(?![\w_:-])', 'Voxys Connect', text).strip()


def references(node, found):
    if isinstance(node, dict):
        if isinstance(node.get('$ref'), str):
            found.add(node['$ref'])
        for value in node.values():
            references(value, found)
    elif isinstance(node, list):
        for value in node:
            references(value, found)
    return found


def used_components(paths, components):
    seen, todo = set(), references(paths, set())
    while todo:
        ref = todo.pop()
        if ref in seen:
            continue
        seen.add(ref)
        _, _, kind, name = ref.split('/')
        todo |= references(components[kind][name], set()) - seen
    out = {'securitySchemes': components['securitySchemes']}
    for ref in sorted(seen):
        _, _, kind, name = ref.split('/')
        out.setdefault(kind, {})[name] = components[kind][name]
    return out


def main(source):
    full = clean(json.loads(pathlib.Path(source).read_text()))
    raw_tags = {tag for item in full['paths'].values() for method in METHODS if method in item for tag in item[method].get('tags', [])}
    placed = {tag for _, _, tags in AREAS.values() for tag in tags}
    unknown = raw_tags - placed - HIDDEN
    if unknown:
        sys.exit(f'Put these topics into AREAS or HIDDEN first: {sorted(unknown)}')

    target, groups, total = ROOT / 'api-reference', [], 0
    for old in target.glob('*_swagger.json'):
        old.unlink()
    for area, (title, about, tags) in AREAS.items():
        paths, order = {}, []
        for path, item in full['paths'].items():
            if HIDDEN_PATHS.search(path):
                continue
            verbs = {m: copy.deepcopy(item[m]) for m in METHODS if m in item and (item[m].get('tags') or ['-'])[0] in tags}
            if not verbs:
                continue
            # Rails answers PUT and PATCH the same way: one page is enough
            if 'put' in verbs and verbs.get('patch', {}).get('summary') == verbs['put'].get('summary'):
                del verbs['put']
            verbs = {m: o for m, o in verbs.items() if not re.search('installation super admin|WHATSAPP_TOPUP_SECRET', o.get('description') or '')}
            for operation in verbs.values():
                tag = operation['tags'][0]
                name = app_tag(path) if tag == 'Apps' else shown(tag)
                operation['tags'] = [name]
                order.append((tags.index(tag), name))
            if not verbs:
                continue
            paths[path] = {**verbs, **({'parameters': item['parameters']} if 'parameters' in item else {})}
        names = list(dict.fromkeys(name for _, name in sorted(order, key=lambda pair: pair[0])))
        document = {'openapi': full['openapi'], 'info': {'title': f'Voxys Connect: {title}', 'description': about, 'version': '4.21.0'},
                    'servers': [{'url': SERVER}], 'tags': [{'name': name} for name in names], 'paths': paths,
                    'components': used_components(paths, full['components'])}
        (target / f'{area}_swagger.json').write_text(json.dumps(document, indent=2, ensure_ascii=False) + '\n')
        groups.append({'group': title, 'openapi': f'/api-reference/{area}_swagger.json'})
        count = sum(1 for item in paths.values() for m in METHODS if m in item)
        total += count
        print(f'{title}: {count} endpoints in {len(names)} topics')

    docs = json.loads((ROOT / 'docs.json').read_text())
    slug = lambda text: re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')
    moved = {slug(old): slug(new) for old, new in NAMES.items() if slug(old) != slug(new)}
    others = [r for r in docs.get('redirects', []) if not r['source'].startswith('/api-reference/')]
    docs['redirects'] = others + [{'source': f'/api-reference/{old}/:slug*', 'destination': f'/api-reference/{new}/:slug*'} for old, new in moved.items()]
    anchor = next(a for a in docs['navigation']['anchors'] if a['anchor'] == 'API Reference')
    start = next(g for g in anchor['groups'] if g['group'] == 'Getting Started')
    apps = next(g for g in groups if g['group'] == 'Apps')
    apps['pages'] = ['api-reference/apps-guide']
    anchor['groups'] = [start, *groups]
    (ROOT / 'docs.json').write_text(json.dumps(docs, indent=2, ensure_ascii=False) + '\n')
    print(f'{total} endpoints')


if __name__ == '__main__':
    main(sys.argv[1])
