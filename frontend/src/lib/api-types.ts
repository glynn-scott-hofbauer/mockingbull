// Generated from the Python API by `npm run types`. Don't edit by hand.

export interface paths {
    "/api/status": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Status */
        get: operations["status_api_status_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/agents": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Agents */
        get: operations["agents_api_agents_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/{mode}/portfolio": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Portfolio */
        get: operations["portfolio_api__mode__portfolio_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/{mode}/trades": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Trades
         * @description Newest first, each linked to the run that proposed it, if it was recorded.
         */
        get: operations["trades_api__mode__trades_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/{mode}/risk": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Risk Limits */
        get: operations["risk_limits_api__mode__risk_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/{mode}/runs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Runs
         * @description Newest first.
         */
        get: operations["runs_api__mode__runs_get"];
        put?: never;
        /** Start */
        post: operations["start_api__mode__runs_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/{mode}/runs/{id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Run */
        get: operations["run_api__mode__runs__id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/{mode}/runs/{id}/stream": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Stream
         * @description Server-sent events: the whole record, each time it changes.
         */
        get: operations["stream_api__mode__runs__id__stream_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/demo/reset": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Reset
         * @description Put the demo back to how it started. There is no live version of this.
         */
        post: operations["reset_api_demo_reset_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        /** ActiveRun */
        ActiveRun: {
            /**
             * Mode
             * @enum {string}
             */
            mode: "demo" | "live";
            /** Id */
            id: string;
        };
        /**
         * AgentInfo
         * @description An agent that exists and runs. There is no entry for ones that don't.
         */
        AgentInfo: {
            /** Name */
            name: string;
            /** Title */
            title: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "analyst" | "executive";
            /**
             * Specialty
             * @enum {string}
             */
            specialty: "company" | "technical" | "fundamental" | "market" | "sentiment" | "research" | "executive";
            /** Ticker */
            ticker: string | null;
            /** Instructions */
            instructions: string;
            /** Tools */
            tools: components["schemas"]["ToolInfo"][];
        };
        /** AgentOutcome */
        AgentOutcome: {
            /** Name */
            name: string;
            /** Title */
            title: string;
            /**
             * Status
             * @enum {string}
             */
            status: "waiting" | "working" | "validating" | "done" | "failed" | "skipped";
            /** Started At */
            started_at: string | null;
            /** Finished At */
            finished_at: string | null;
            /** Stance */
            stance: string | null;
            /** Confidence */
            confidence: string | null;
            /** Summary */
            summary: string | null;
            /** Error */
            error: string | null;
            usage: components["schemas"]["UsageRecord"] | null;
        };
        /** AgentRun */
        AgentRun: {
            /** Name */
            name: string;
            /** Title */
            title: string;
            /**
             * Specialty
             * @enum {string}
             */
            specialty: "company" | "technical" | "fundamental" | "market" | "sentiment" | "research" | "executive";
            /** Ticker */
            ticker: string | null;
            /**
             * Status
             * @default waiting
             * @enum {string}
             */
            status: "waiting" | "working" | "validating" | "done" | "failed" | "skipped";
            /** Started At */
            started_at?: string | null;
            /** Finished At */
            finished_at?: string | null;
            /** Instructions */
            instructions?: string | null;
            /** Model */
            model?: string | null;
            /** Input Json */
            input_json?: string | null;
            /**
             * Reads
             * @default []
             */
            reads: components["schemas"]["ToolRead"][];
            /**
             * Facts
             * @default []
             */
            facts: components["schemas"]["Fact"][];
            report?: components["schemas"]["AnalystReport"] | null;
            decision?: components["schemas"]["ExecutiveDecision"] | null;
            /** Error */
            error?: string | null;
            usage?: components["schemas"]["UsageRecord"] | null;
        };
        /**
         * AnalystReport
         * @description What every analyst returns.
         */
        AnalystReport: {
            /**
             * Stance
             * @enum {string}
             */
            stance: "bullish" | "neutral" | "bearish";
            /**
             * Confidence
             * @enum {string}
             */
            confidence: "low" | "medium" | "high";
            /** Summary */
            summary: string;
            /** Claims */
            claims: components["schemas"]["Claim"][];
        };
        /** Caps */
        Caps: {
            /** Tokens Per Run */
            tokens_per_run: number;
            /** Tokens Per Reply */
            tokens_per_reply: number;
            /** Requests Per Agent */
            requests_per_agent: number;
            /** Cost Per Run Usd */
            cost_per_run_usd: number | null;
        };
        /** CheckRecord */
        CheckRecord: {
            /** Id */
            id: string;
            /** Label */
            label: string;
            /** Rule */
            rule: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "max" | "min" | "never";
            /** Limit */
            limit: number | null;
            /** Unit */
            unit: ("share" | "trades" | "days") | null;
            /**
             * Status
             * @enum {string}
             */
            status: "passed" | "failed" | "skipped";
            /** Measured */
            measured: number | null;
            /** Reasons */
            reasons: string[];
            /** Note */
            note: string;
        };
        /** Claim */
        Claim: {
            /** Statement */
            statement: string;
            /**
             * Sources
             * @description Ids of facts from your tools
             */
            sources: string[];
        };
        /**
         * ExecutiveDecision
         * @description What the executive returns. No proposal means do nothing.
         */
        ExecutiveDecision: {
            /** Reasoning */
            reasoning: string;
            proposal: components["schemas"]["TradeProposal"] | null;
        };
        /**
         * Exposure
         * @description A limit, and where the portfolio stands against it before any new trade.
         */
        Exposure: {
            /** Id */
            id: string;
            /** Label */
            label: string;
            /** Rule */
            rule: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "max" | "min" | "never";
            /** Limit */
            limit: number | null;
            /** Unit */
            unit: ("share" | "trades" | "days") | null;
            /** Current */
            current: number | null;
            /** Note */
            note: string;
        };
        /**
         * Fact
         * @description One piece of evidence. Agents cite facts by `id`.
         */
        Fact: {
            /** Id */
            id: string;
            /** Label */
            label: string;
            /** Value */
            value: string;
        };
        /** HTTPValidationError */
        HTTPValidationError: {
            /** Detail */
            detail?: components["schemas"]["ValidationError"][];
        };
        /** Holding */
        Holding: {
            /** Ticker */
            ticker: string;
            /** Shares */
            shares: number;
            /** Average Cost */
            average_cost: number;
            /** Cost */
            cost: number;
            /** Price */
            price: number | null;
            /** Price As Of */
            price_as_of: string | null;
            /** Value */
            value: number | null;
            /** Unrealized */
            unrealized: number | null;
            /** Unrealized Share */
            unrealized_share: number | null;
            /** Weight */
            weight: number | null;
        };
        /** LedgerRow */
        LedgerRow: {
            /** Id */
            id: number;
            /**
             * Trade Date
             * Format: date
             */
            trade_date: string;
            /** Executed At */
            executed_at: string | null;
            /** Ticker */
            ticker: string;
            /**
             * Side
             * @enum {string}
             */
            side: "buy" | "sell";
            /** Quantity */
            quantity: number;
            /** Price */
            price: number;
            /** Value */
            value: number;
            /** Rationale */
            rationale: string;
            /** Realized */
            realized: number | null;
            /** Run Id */
            run_id?: string | null;
        };
        /** PortfolioView */
        PortfolioView: {
            /** Starting Cash */
            starting_cash: number;
            /** Cash */
            cash: number;
            /** Cash Weight */
            cash_weight: number | null;
            /** Total */
            total: number | null;
            /** Total Return */
            total_return: number | null;
            /** Total Return Share */
            total_return_share: number | null;
            /** Realized */
            realized: number;
            /** Unrealized */
            unrealized: number | null;
            /** Holdings */
            holdings: components["schemas"]["Holding"][];
            /** History */
            history: components["schemas"]["ValuePoint"][];
            /** Trades Today */
            trades_today: number;
            /** Price Warning */
            price_warning: string | null;
        };
        /** QuoteRecord */
        QuoteRecord: {
            /** Ticker */
            ticker: string;
            /** Price */
            price: number;
            /**
             * As Of
             * Format: date
             */
            as_of: string;
        };
        /** RunRecord */
        RunRecord: {
            /** Id */
            id: string;
            /**
             * Mode
             * @enum {string}
             */
            mode: "demo" | "live";
            /** Label */
            label: string | null;
            /** Model */
            model: string | null;
            /**
             * Status
             * @default running
             * @enum {string}
             */
            status: "running" | "approved" | "rejected" | "no_trade" | "failed" | "interrupted";
            /**
             * Headline
             * @default Running
             */
            headline: string;
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
            /** Finished At */
            finished_at?: string | null;
            /** Agents */
            agents: components["schemas"]["AgentRun"][];
            /** Stages */
            stages: components["schemas"]["Stage"][];
            /**
             * Quotes
             * @default []
             */
            quotes: components["schemas"]["QuoteRecord"][];
            /**
             * Checks
             * @default []
             */
            checks: components["schemas"]["CheckRecord"][];
            trade?: components["schemas"]["TradeRecord"] | null;
            /** Failure */
            failure?: string | null;
            /**
             * Timeline
             * @default []
             */
            timeline: components["schemas"]["TimelineEntry"][];
        };
        /** RunSummary */
        RunSummary: {
            /** Id */
            id: string;
            /** Label */
            label: string | null;
            /** Model */
            model: string | null;
            /**
             * Status
             * @enum {string}
             */
            status: "running" | "approved" | "rejected" | "no_trade" | "failed" | "interrupted";
            /** Headline */
            headline: string;
            /**
             * Started At
             * Format: date-time
             */
            started_at: string;
            /** Finished At */
            finished_at: string | null;
            proposal: components["schemas"]["TradeProposal"] | null;
            /** Stages */
            stages: components["schemas"]["Stage"][];
            /** Checks */
            checks: components["schemas"]["CheckRecord"][];
            /** Failure */
            failure: string | null;
            /** Trade Id */
            trade_id: number | null;
            /** Agents */
            agents: components["schemas"]["AgentOutcome"][];
        };
        /** Stage */
        Stage: {
            /**
             * Id
             * @enum {string}
             */
            id: "research" | "report_validation" | "executive" | "decision_validation" | "risk" | "ledger";
            /**
             * Status
             * @default waiting
             * @enum {string}
             */
            status: "waiting" | "active" | "done" | "blocked" | "failed" | "skipped";
            /** Started At */
            started_at?: string | null;
            /** Finished At */
            finished_at?: string | null;
        };
        /** StartRun */
        StartRun: {
            /** Story */
            story?: string | null;
            /**
             * Accept Cost
             * @default false
             */
            accept_cost: boolean;
        };
        /** Started */
        Started: {
            /** Id */
            id: string;
        };
        /** Status */
        Status: {
            /** Workspaces */
            workspaces: components["schemas"]["WorkspaceInfo"][];
            active_run: components["schemas"]["ActiveRun"] | null;
            caps: components["schemas"]["Caps"];
        };
        /** StoryInfo */
        StoryInfo: {
            /** Id */
            id: string;
            /** Title */
            title: string;
            /** Description */
            description: string;
        };
        /** TimelineEntry */
        TimelineEntry: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            /**
             * Stage
             * @enum {string}
             */
            stage: "research" | "report_validation" | "executive" | "decision_validation" | "risk" | "ledger";
            /** Agent */
            agent: string | null;
            /**
             * Tone
             * @enum {string}
             */
            tone: "info" | "good" | "bad";
            /** Text */
            text: string;
        };
        /** ToolInfo */
        ToolInfo: {
            /** Name */
            name: string;
            /** Description */
            description: string;
        };
        /** ToolRead */
        ToolRead: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            /** Tool */
            tool: string;
            /** Asked */
            asked: string;
            /** Fact Ids */
            fact_ids: string[];
            /** Error */
            error: string | null;
        };
        /**
         * TradeProposal
         * @description What an agent may ask for.
         *
         *     There is no price field on purpose: prices come from data, never from an agent.
         */
        TradeProposal: {
            /** Ticker */
            ticker: string;
            /**
             * Side
             * @enum {string}
             */
            side: "buy" | "sell";
            /**
             * Quantity
             * @description Whole shares
             */
            quantity: number;
            /** Rationale */
            rationale: string;
        };
        /** TradeRecord */
        TradeRecord: {
            /** Id */
            id: number;
            /**
             * Trade Date
             * Format: date
             */
            trade_date: string;
            /** Executed At */
            executed_at: string | null;
            /** Ticker */
            ticker: string;
            /**
             * Side
             * @enum {string}
             */
            side: "buy" | "sell";
            /** Quantity */
            quantity: number;
            /** Price */
            price: number;
            /** Value */
            value: number;
        };
        /** UsageRecord */
        UsageRecord: {
            /** Input Tokens */
            input_tokens: number;
            /** Output Tokens */
            output_tokens: number;
            /** Requests */
            requests: number;
            /** Cost Usd */
            cost_usd: number | null;
        };
        /** ValidationError */
        ValidationError: {
            /** Location */
            loc: (string | number)[];
            /** Message */
            msg: string;
            /** Error Type */
            type: string;
            /** Input */
            input?: unknown;
            /** Context */
            ctx?: Record<string, never>;
        };
        /** ValuePoint */
        ValuePoint: {
            /**
             * Day
             * Format: date
             */
            day: string;
            /** Value */
            value: number;
            /** Cash */
            cash: number;
        };
        /** WorkspaceInfo */
        WorkspaceInfo: {
            /**
             * Mode
             * @enum {string}
             */
            mode: "demo" | "live";
            /** Ready */
            ready: boolean;
            /** Missing */
            missing: string[];
            /** Problem */
            problem: string | null;
            /** Model */
            model: string | null;
            /** Stories */
            stories: components["schemas"]["StoryInfo"][];
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    status_api_status_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Status"];
                };
            };
        };
    };
    agents_api_agents_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AgentInfo"][];
                };
            };
        };
    };
    portfolio_api__mode__portfolio_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                mode: "demo" | "live";
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PortfolioView"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    trades_api__mode__trades_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                mode: "demo" | "live";
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LedgerRow"][];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    risk_limits_api__mode__risk_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                mode: "demo" | "live";
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Exposure"][];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    runs_api__mode__runs_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                mode: "demo" | "live";
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RunSummary"][];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    start_api__mode__runs_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                mode: "demo" | "live";
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["StartRun"];
            };
        };
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Started"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    run_api__mode__runs__id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: string;
                mode: "demo" | "live";
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RunRecord"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    stream_api__mode__runs__id__stream_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: string;
                mode: "demo" | "live";
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    reset_api_demo_reset_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
}
